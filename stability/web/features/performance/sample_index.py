"""Disposable sample index for filtered pages over file-backed monitoring data."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from typing import Any, Callable, Mapping

from stability.time_utils import coerce_datetime


logger = logging.getLogger(__name__)
_TERMINAL_RUNS = {"success", "failed", "partial_failed", "cancelled", "precheck_failed"}


class PerformanceSampleIndex:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        # A temporary SQLite database bounds Python memory and needs no runtime migration.
        self._db = sqlite3.connect("", check_same_thread=False)
        self._db.executescript("""
            CREATE TABLE samples (
                run_id TEXT, ordinal INTEGER, captured_at TEXT, run_created_at TEXT,
                sample_date TEXT, window_offset REAL, keyword TEXT,
                run_status TEXT, instance_status TEXT, package_name TEXT,
                scenario TEXT, device_id TEXT, backend TEXT, trace_available INTEGER,
                payload TEXT, PRIMARY KEY (run_id, ordinal)
            );
            CREATE INDEX sample_order ON samples(captured_at DESC, run_created_at DESC);
        """)
        self._sources = {}

    def refresh(
        self,
        history: Any,
        *,
        run_limit: int,
        source_signature: Callable[[Mapping[str, Any]], tuple],
        load_entries: Callable[[dict[str, Any]], list[dict[str, Any]]],
    ) -> None:
        runs = list(history.list_runs(limit=run_limit)) if history is not None else []
        seen = set()
        for run in runs:
            run_id = str(run.get("run_id") or "")
            if not run_id:
                continue
            seen.add(run_id)
            run_signature = json.dumps(run, sort_keys=True, default=str)
            previous = self._sources.get(run_id)
            try:
                if (
                    previous
                    and previous[0] == run_signature
                    and previous[2][1]
                    and run.get("run_status") in _TERMINAL_RUNS
                ):
                    detail = previous[1]
                else:
                    detail = dict(history.get_run_detail(run_id))
                detail.setdefault("run_id", run_id)
                signature = (
                    json.dumps(detail, sort_keys=True, default=str),
                    source_signature(detail),
                )
                if previous and previous[2] == signature:
                    self._sources[run_id] = (run_signature, detail, signature)
                    continue
                entries = load_entries(detail)
            except Exception:
                logger.exception(
                    "Unable to index monitoring samples for run %s", run_id
                )
                seen.discard(run_id)
                continue
            self._replace_run(run_id, entries)
            self._sources[run_id] = (run_signature, detail, signature)
        for run_id in set(self._sources) - seen:
            with self._db:
                self._db.execute("DELETE FROM samples WHERE run_id = ?", (run_id,))
            del self._sources[run_id]

    def _replace_run(self, run_id: str, entries: list[dict[str, Any]]) -> None:
        first_timestamps = {}
        for entry in entries:
            timestamp = coerce_datetime(
                entry.get("raw_captured_at") or entry.get("captured_at") or ""
            )
            key = str(entry.get("instance_id") or "")
            if timestamp is not None:
                first_timestamps[key] = min(
                    first_timestamps.get(key, timestamp), timestamp
                )
        rows = []
        for ordinal, entry in enumerate(entries):
            timestamp = coerce_datetime(
                entry.get("raw_captured_at") or entry.get("captured_at") or ""
            )
            first = first_timestamps.get(str(entry.get("instance_id") or ""))
            offset = (
                (timestamp - first).total_seconds()
                if timestamp is not None and first is not None
                else None
            )
            captured_at = str(entry.get("captured_at") or "")
            created_at = str(entry.get("run_created_at") or "")
            keyword = " ".join(
                str(entry.get(key) or "")
                for key in (
                    "run_id",
                    "task_id",
                    "task_name",
                    "package_name",
                    "template_type",
                    "run_status",
                    "instance_status",
                    "backend",
                    "device_id",
                )
            ).lower()
            rows.append(
                (
                    run_id,
                    ordinal,
                    captured_at,
                    created_at,
                    (captured_at or created_at)[:10],
                    offset,
                    keyword,
                    str(entry.get("run_status") or "").lower(),
                    str(entry.get("instance_status") or "").lower(),
                    str(entry.get("package_name") or "").lower(),
                    str(entry.get("template_type") or "").lower(),
                    str(entry.get("device_id") or "").lower(),
                    str(entry.get("backend") or "unknown").lower(),
                    int(bool(entry.get("trace_available"))),
                    json.dumps(entry, ensure_ascii=False),
                )
            )
        with self._db:
            self._db.execute("DELETE FROM samples WHERE run_id = ?", (run_id,))
            self._db.executemany(
                "INSERT INTO samples VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                rows,
            )

    def query(
        self,
        filters: Mapping[str, Any],
        *,
        window_seconds: int,
        include_all_entries: bool,
        run_id: str = "",
    ) -> dict[str, Any]:
        conditions = ["(window_offset IS NULL OR window_offset <= ?)"]
        args = [window_seconds]
        for name, column in (
            ("keyword", "keyword"),
            ("package_name", "package_name"),
            ("device_id", "device_id"),
        ):
            if value := str(filters.get(name) or "").lower():
                conditions.append(f"instr({column}, ?) > 0")
                args.append(value)
        for name in ("scenario", "backend"):
            if value := str(filters.get(name) or "").lower():
                conditions.append(f"{name} = ?")
                args.append(value)
        if status := str(filters.get("status") or "").lower():
            conditions.append("(run_status = ? OR instance_status = ?)")
            args.extend([status, status])
        for name, operator in (("created_from", ">="), ("created_to", "<=")):
            if value := str(filters.get(name) or "")[:10]:
                conditions.append(f"(sample_date = '' OR sample_date {operator} ?)")
                args.append(value)
        if run_id:
            conditions.append("run_id = ?")
            args.append(run_id)
        where = " AND ".join(conditions)
        total, run_count, trace_count, latest = self._db.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT run_id), COALESCE(SUM(trace_available), 0), MAX(captured_at) FROM samples WHERE {where}",
            args,
        ).fetchone()
        backend_counts = dict(
            self._db.execute(
                f"SELECT backend, COUNT(*) FROM samples WHERE {where} GROUP BY backend ORDER BY backend",
                args,
            )
        )
        order = "ORDER BY captured_at DESC, run_created_at DESC, run_id, ordinal"
        offset = (int(filters["page"]) - 1) * int(filters["page_size"])
        page_rows = self._db.execute(
            f"SELECT payload FROM samples WHERE {where} {order} LIMIT ? OFFSET ?",
            [*args, int(filters["page_size"]), offset],
        )
        page = [json.loads(row[0]) for row in page_rows]
        all_entries = None
        if include_all_entries:
            all_entries = [
                json.loads(row[0])
                for row in self._db.execute(
                    f"SELECT payload FROM samples WHERE {where} {order}", args
                )
            ]
        groups = []
        for group_run, count, captured in self._db.execute(
            f"SELECT run_id, COUNT(*), MAX(captured_at) FROM samples WHERE {where} GROUP BY run_id ORDER BY MAX(captured_at) DESC LIMIT 24",
            args,
        ).fetchall():
            row = self._db.execute(
                f"SELECT payload FROM samples WHERE {where} AND run_id = ? {order} LIMIT 1",
                [*args, group_run],
            ).fetchone()
            groups.append(
                {**json.loads(row[0]), "sample_count": count, "captured_at": captured}
            )
        return {
            "entries": page,
            "all_entries": all_entries,
            "trend_groups": groups,
            "total": total,
            "summary": {
                "sample_count": total,
                "monitored_run_count": run_count,
                "trace_count": trace_count,
                "backend_counts": backend_counts,
                "latest_sample_at": latest or "",
            },
        }
