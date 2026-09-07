import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from stability.web.application import WebPortalApplication
from stability.web.features.performance.metrics_cards import (
    PerformanceMetricsCardsMixin,
)
from tests import test_web_performance_trends as trend_fixtures


class PerformanceSampleIndexTest(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.detail = trend_fixtures.WebPerformanceTrendTest()._build_detail(
            self.root, sample_count=5
        )
        self.calls = []
        self.run_count = 400

        def list_runs(limit):
            return [
                {"run_id": f"run-{index:03}", "run_status": "success"}
                for index in range(min(limit, self.run_count))
            ]

        def get_detail(run_id):
            self.calls.append(run_id)
            return {**self.detail, "run_id": run_id}

        self.app = WebPortalApplication(
            SimpleNamespace(
                run_history_service=SimpleNamespace(
                    list_runs=list_runs, get_run_detail=get_detail
                )
            )
        )

    def test_pagination_reuses_index_and_only_materializes_current_page(self):
        with patch.object(
            self.app,
            "_decorate_run_detail_instances",
            wraps=self.app._decorate_run_detail_instances,
        ) as parse:
            first = self.app._performance_payload({}, _include_all_entries=False)
            self.assertEqual(len(self.calls), 30)
            self.assertEqual(parse.call_count, 30)
            second = self.app._performance_payload(
                {"page": ["2"]}, _include_all_entries=False
            )
            self.assertEqual(len(self.calls), 30)
            self.assertEqual(parse.call_count, 30)
        self.assertEqual(len(first["entries"]), 20)
        self.assertEqual(len(second["entries"]), 20)
        self.assertIsNone(second["all_entries"])
        self.assertEqual(second["pagination"]["total"], 150)
        self.assertEqual(len(second["trend_groups"]), 24)
        self.assertNotEqual(first["entries"], second["entries"])

    def test_compatibility_api_retains_full_entries_in_requested_window(self):
        status, _, body = self.app.handle_request(
            "/api/performance?run_limit=2&page_size=3"
        )
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["entries"]), 3)
        self.assertEqual(len(payload["all_entries"]), 10)
        self.assertEqual(payload["summary"]["sample_count"], 10)

    def test_changed_and_removed_sample_files_invalidate_index(self):
        self.run_count = 1
        initial = self.app._performance_payload({})
        self.assertEqual(initial["pagination"]["total"], 5)
        path = self.root / "monitoring" / "samples.json"
        samples = json.loads(path.read_text())
        samples.append({**samples[-1], "timestamp": "2026-05-16T00:00:06"})
        path.write_text(json.dumps(samples))
        self.assertEqual(self.app._performance_payload({})["pagination"]["total"], 6)
        path.unlink()
        (path.parent / "snapshot.json").unlink()
        self.assertEqual(self.app._performance_payload({})["pagination"]["total"], 0)

    def test_removed_runs_are_evicted(self):
        self.app._performance_payload({})
        self.run_count = 0
        payload = self.app._performance_payload({})
        self.assertEqual(payload["pagination"]["total"], 0)
        self.assertEqual(payload["all_entries"], [])

    def test_query_filters_match_existing_filter_contract(self):
        self.run_count = 2
        all_entries = self.app._performance_payload({})["all_entries"]
        for query in (
            {"keyword": ["RUN-001"]},
            {"keyword": ["%_' OR 1=1"]},
            {"status": ["success"]},
            {"status": ["failed"]},
            {"device_id": ["DEVICE-1"]},
            {"package_name": ["EXAMPLE"]},
            {"scenario": ["monkey"]},
            {"backend": ["adb_collector"]},
            {"created_from": ["2026-05-17"]},
            {"created_to": ["2026-05-15"]},
        ):
            with self.subTest(query=query):
                filters = self.app._admin_list_filters(query, default_page_size=20)
                expected = [
                    entry
                    for entry in all_entries
                    if self.app._performance_entry_matches_filters(entry, filters)
                ]
                result = self.app._performance_payload(query)
                self.assertEqual(result["all_entries"], expected)
                self.assertEqual(
                    result["summary"], self.app._performance_entries_summary(expected)
                )

    def test_window_filter_does_not_require_reindexing(self):
        self.run_count = 1
        path = self.root / "monitoring" / "samples.json"
        samples = json.loads(path.read_text())
        samples[-1]["timestamp"] = "2026-05-16T02:00:00"
        path.write_text(json.dumps(samples))
        with patch.object(
            self.app,
            "_decorate_run_detail_instances",
            wraps=self.app._decorate_run_detail_instances,
        ) as parse:
            self.assertEqual(
                self.app._performance_payload({"window_hours": ["24"]})["pagination"][
                    "total"
                ],
                5,
            )
            self.assertEqual(
                self.app._performance_payload({"window_hours": ["1"]})["pagination"][
                    "total"
                ],
                4,
            )
            self.assertEqual(parse.call_count, 1)

    def test_chart_reduction_preserves_endpoints_and_spikes(self):
        series = [{"value": 10, "index": index} for index in range(5000)]
        series[49]["value"] = 1000
        series[71]["value"] = -1000
        reduced = PerformanceMetricsCardsMixin._performance_chart_points(series)
        self.assertLessEqual(len(reduced), 512)
        self.assertEqual(reduced[0], series[0])
        self.assertEqual(reduced[-1], series[-1])
        self.assertIn(series[49], reduced)
        self.assertIn(series[71], reduced)

    def test_lazy_trend_response_only_contains_selected_run(self):
        self.run_count = 2
        payload = self.app._performance_payload({}, _trend_run_id="run-001")
        self.assertEqual(
            {item["run_id"] for item in payload["all_entries"]}, {"run-001"}
        )
