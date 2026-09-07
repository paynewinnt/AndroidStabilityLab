from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import timedelta
import json
import multiprocessing
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest

from stability.app.integration_outbox_service import IntegrationOutboxService


def publish(service, target="fixture"):
    return service.publish_event(
        event_type="fixture.updated",
        target_type="fixture",
        target_id=target,
        created_by="test",
    )


def publish_batch(root):
    service = IntegrationOutboxService(root_dir=root)
    for index in range(5):
        publish(service, str(index))


class OutboxDeliverySafetyTest(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def service(self, transport):
        return IntegrationOutboxService(
            root_dir=self.root, delivery_transport=transport, retry_delay_seconds=10
        )

    def register(self, service, name):
        service.register_webhook(
            name=name,
            url=f"http://127.0.0.1:9999/{name}",
            created_by="test",
            subscribed_event_types=["fixture.updated"],
            delivery_channel=name,
        )

    def test_event_published_during_delivery_is_not_lost(self):
        def transport(*args):
            publish(service, "new-event")
            return 200, "ok"

        service = self.service(transport)
        self.register(service, "first")
        publish(service, "original")
        service.deliver_pending_events(webhook_name="first")
        self.assertEqual(
            {item.target_id for item in service.list_events()},
            {"original", "new-event"},
        )
        self.assertEqual(
            {item.delivery_status for item in service.list_events()},
            {"delivered", "pending"},
        )

    def test_concurrent_process_publish_does_not_lose_events(self):
        with ProcessPoolExecutor(
            max_workers=2, mp_context=multiprocessing.get_context("spawn")
        ) as executor:
            list(executor.map(publish_batch, [str(self.root)] * 2))
        self.assertEqual(len(self.service(lambda *args: (200, "ok")).list_events()), 10)

    def test_two_subscribers_deliver_once_with_independent_retry(self):
        calls = []

        def transport(url, headers, body):
            name = url.rsplit("/", 1)[-1]
            calls.append((name, int(headers["X-ASL-Delivery-Attempt"])))
            return (503, "unavailable") if calls == [("first", 1)] else (200, "ok")

        service = self.service(transport)
        for name in ("first", "second"):
            self.register(service, name)
        event = publish(service)
        service.deliver_pending_events(webhook_name="first", now=event.created_at)
        service.deliver_pending_events(webhook_name="second", now=event.created_at)
        self.assertEqual(service.list_events()[0].delivery_status, "retry_pending")
        self.assertEqual(
            service.deliver_pending_events(webhook_name="first", now=event.created_at)[
                "attempted_count"
            ],
            0,
        )
        summary = service.build_delivery_acceptance_summary(
            delivery_channels=["second"]
        )
        self.assertEqual(summary["success_count"], 1)
        self.assertEqual(summary["retry_count"], 0)
        service.deliver_pending_events(
            webhook_name="first", now=event.created_at + timedelta(seconds=10)
        )
        service.deliver_pending_events(
            webhook_name="second", now=event.created_at + timedelta(seconds=10)
        )
        self.assertEqual(calls, [("first", 1), ("second", 1), ("first", 2)])
        self.assertEqual(service.list_events()[0].delivery_status, "delivered")
        self.assertEqual(len(service.list_events()[0].consumer_receipts), 2)

    def test_parallel_subscribers_merge_receipts_without_overwriting(self):
        barrier = threading.Barrier(2)

        def transport(*args):
            barrier.wait(timeout=3)
            return 200, "ok"

        service = self.service(transport)
        for name in ("first", "second"):
            self.register(service, name)
        publish(service)
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(
                executor.map(
                    lambda name: self.service(transport).deliver_pending_events(
                        webhook_name=name
                    ),
                    ["first", "second"],
                )
            )
        self.assertEqual(sum(item["delivered_count"] for item in results), 2)
        event = service.list_events()[0]
        self.assertEqual(
            {item.webhook_name for item in event.consumer_receipts}, {"first", "second"}
        )

    def test_duplicate_delivery_workers_send_only_once(self):
        calls = []
        barrier = threading.Barrier(2)

        def transport(*args):
            calls.append(True)
            return 200, "ok"

        service = self.service(transport)
        self.register(service, "first")
        publish(service)

        def deliver(_):
            barrier.wait(timeout=3)
            return self.service(transport).deliver_pending_events(webhook_name="first")

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(deliver, range(2)))
        self.assertEqual(len(calls), 1)
        self.assertEqual(sum(item["deduplicated_count"] for item in results), 1)

    def test_dead_letter_replay_only_resets_target_subscriber(self):
        calls = []

        def transport(url, headers, body):
            name = url.rsplit("/", 1)[-1]
            calls.append(name)
            return (400, "bad request") if calls == ["first"] else (200, "ok")

        service = self.service(transport)
        for name in ("first", "second"):
            self.register(service, name)
        event = publish(service)
        service.deliver_pending_events(webhook_name="first")
        service.deliver_pending_events(webhook_name="second")
        self.assertEqual(
            service.replay_dead_lettered_events(webhook_name="second")[
                "replayed_count"
            ],
            0,
        )
        self.assertEqual(
            service.replay_dead_lettered_events(
                webhook_name="first", event_ids=[event.event_id]
            )["replayed_count"],
            1,
        )
        service.deliver_pending_events(webhook_name="first")
        service.deliver_pending_events(webhook_name="second")
        self.assertEqual(calls, ["first", "second", "first"])
        self.assertEqual(
            next(
                item
                for item in service.list_events()
                if item.event_id == event.event_id
            ).delivery_status,
            "delivered",
        )

    def test_legacy_delivered_receipt_does_not_block_new_subscriber(self):
        service = self.service(lambda *args: (200, "ok"))
        self.register(service, "first")
        publish(service)
        service.deliver_pending_events(webhook_name="first")
        path = self.root / "events.json"
        registry = json.loads(path.read_text())
        registry[0].pop("deliveries")
        path.write_text(json.dumps(registry))
        self.register(service, "second")
        self.assertEqual(
            service.deliver_pending_events(webhook_name="second")["delivered_count"], 1
        )
        self.assertEqual(
            service.deliver_pending_events(webhook_name="first")["attempted_count"], 0
        )

    def test_corrupt_registry_is_not_silently_overwritten(self):
        path = self.root / "events.json"
        path.write_text("truncated JSON")
        with self.assertRaises(json.JSONDecodeError):
            publish(self.service(lambda *args: (200, "ok")))
        self.assertEqual(path.read_text(), "truncated JSON")
