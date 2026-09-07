"""Per-subscriber delivery state inside the existing outbox registry format."""

from __future__ import annotations

from typing import Any, Mapping, Sequence


_DEFAULT_STATE = {
    "delivery_status": "pending",
    "attempt_count": 0,
    "last_attempt_at": None,
    "delivered_at": None,
    "last_error": "",
    "next_retry_at": None,
    "signature": "",
    "retry_backoff_seconds": 0,
    "last_response_code": None,
    "dead_lettered_at": None,
    "failure_category": "",
    "alert_status": "none",
    "alert_count": 0,
    "last_alert_at": None,
    "consumer_receipts": [],
    "replay_receipts": [],
    "operator_receipts": [],
}


def delivery_payload(
    raw: Mapping[str, Any], webhook_name: str, *, legacy_webhook_name: str = ""
) -> dict[str, Any]:
    states = dict(raw.get("deliveries", {}) or {})
    state = states.get(webhook_name)
    if state is None:
        receipts = [
            item
            for item in raw.get("consumer_receipts", ())
            if item.get("webhook_name") == webhook_name
        ]
        if receipts:
            state = {
                **_DEFAULT_STATE,
                "delivery_status": "delivered",
                "consumer_receipts": receipts,
                "attempt_count": max(int(raw.get("attempt_count", 0)), 1),
                "delivered_at": receipts[-1].get("received_at"),
            }
        elif not states and webhook_name == legacy_webhook_name:
            state = {
                key: raw.get(key, default) for key, default in _DEFAULT_STATE.items()
            }
        else:
            state = _DEFAULT_STATE
    return {**raw, **state}


def merge_delivery(
    raw: Mapping[str, Any],
    delivery: Mapping[str, Any],
    *,
    webhook_name: str,
    webhook_names: Sequence[str],
) -> dict[str, Any]:
    names = tuple(dict.fromkeys([*webhook_names, webhook_name]))
    states = dict(raw.get("deliveries", {}) or {})
    for name in names:
        projected = delivery_payload(
            raw, name, legacy_webhook_name=names[0] if len(names) == 1 else ""
        )
        states.setdefault(
            name,
            {
                key: projected.get(key, default)
                for key, default in _DEFAULT_STATE.items()
            },
        )
    states[webhook_name] = {
        key: delivery.get(key, default) for key, default in _DEFAULT_STATE.items()
    }
    relevant = [states[name] for name in names]
    priority = {
        "delivered": 0,
        "pending": 1,
        "retry_pending": 2,
        "failed": 3,
        "dead_letter": 4,
    }
    primary = max(
        relevant,
        key=lambda state: (
            priority.get(state["delivery_status"], 1),
            str(state.get("last_attempt_at") or ""),
        ),
    )
    merged = {
        **raw,
        **primary,
        "deliveries": states,
        "attempt_count": sum(int(state.get("attempt_count", 0)) for state in relevant),
        "alert_count": sum(int(state.get("alert_count", 0)) for state in relevant),
    }
    for key in ("consumer_receipts", "replay_receipts", "operator_receipts"):
        receipts = {item["receipt_id"]: item for item in raw.get(key, ())}
        for state in states.values():
            receipts.update({item["receipt_id"]: item for item in state.get(key, ())})
        merged[key] = list(receipts.values())
    if merged["delivery_status"] != "delivered":
        merged["delivered_at"] = None
    return merged
