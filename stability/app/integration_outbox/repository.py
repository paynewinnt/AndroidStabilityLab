from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
from typing import Any, Mapping, Sequence

from stability.infrastructure.file_io import FileLock, atomic_write_json

from .delivery_state import delivery_payload, merge_delivery

class RepositoryMixin:
    def _registry_lock(self, path: Path) -> FileLock:
        return FileLock(path.with_name(path.name + ".lock"))

    def _delivery_lock(self, webhook_name: str) -> FileLock:
        key = sha256(webhook_name.encode("utf-8")).hexdigest()
        return FileLock(self._root_dir / f".delivery-{key}.lock")

    def _event_for_webhook(self, raw: Mapping[str, Any], webhook_name: str):
        event = self._event_from_payload(raw)
        names = [item.name for item in self.list_webhooks() if self._webhook_accepts_event(item, event)]
        return self._event_from_payload(delivery_payload(raw, webhook_name, legacy_webhook_name=names[0] if len(names) == 1 else ""))

    def _store_event_delivery(self, event, *, webhook_name: str, alert_event=None) -> None:
        with self._registry_lock(self._events_path):
            registry = self._load_event_registry()
            names = [item.name for item in self.list_webhooks() if self._webhook_accepts_event(item, event)]
            for index, raw in enumerate(registry):
                if raw["event_id"] == event.event_id:
                    registry[index] = merge_delivery(raw, self._event_payload(event), webhook_name=webhook_name, webhook_names=names)
                    break
            else:
                raise LookupError(f"Outbox event '{event.event_id}' no longer exists.")
            if alert_event is not None:
                registry.append(self._event_payload(alert_event))
            self._save_registry(self._events_path, registry)

    def _load_event_registry(self) -> list[dict[str, Any]]:
        payload = self._load_registry(self._events_path)
        return [dict(item) for item in payload if isinstance(item, Mapping)]

    def _load_webhook_registry(self) -> list[dict[str, Any]]:
        payload = self._load_registry(self._webhooks_path)
        return [dict(item) for item in payload if isinstance(item, Mapping)]

    @staticmethod
    def _load_registry(path: Path) -> list[Any]:
        if not path.exists():
            return []
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError(f"Invalid outbox registry: {path}")
        return list(payload)

    def _save_registry(self, path: Path, payload: Sequence[Mapping[str, Any]]) -> None:
        atomic_write_json(path, list(payload))
