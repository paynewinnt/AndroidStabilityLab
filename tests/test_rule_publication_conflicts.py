from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from stability.app.rule_governance_service import RuleGovernanceService
from stability.domain.errors import AppError


class RulePublicationConflictTest(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "rules.json"
        self.path.write_text(
            json.dumps(
                {
                    "fingerprint": {"version": "v1"},
                    "regression": {"min_side_issue_groups": 1},
                }
            )
        )
        self.service = RuleGovernanceService(rule_path=self.path)

    def candidate(self, patch):
        candidate = self.service.save_rule_change_candidate(patch)
        self.service.approve_rule_change_candidate(
            candidate_id=candidate.candidate_id, actor_id="cli"
        )
        return candidate.candidate_id

    def test_stale_candidate_cannot_revert_published_rules(self):
        first = self.candidate({"fingerprint": {"version": "v2"}})
        second = self.candidate({"regression": {"min_side_issue_groups": 9}})
        self.service.publish_rule_change_candidate(candidate_id=first)
        before = self.path.read_bytes()
        with self.assertRaises(AppError) as caught:
            self.service.publish_rule_change_candidate(candidate_id=second)
        self.assertEqual(caught.exception.http_status, 409)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(
            self.service.get_rule_change_candidate(second).status, "approved"
        )
        self.assertEqual(len(self.service.list_rule_versions()), 1)

    def test_concurrent_publishers_share_the_same_file_lock(self):
        ids = [
            self.candidate({"fingerprint": {"version": version}})
            for version in ("v2", "v3")
        ]

        def publish(candidate_id):
            try:
                RuleGovernanceService(
                    rule_path=self.path
                ).publish_rule_change_candidate(candidate_id=candidate_id)
                return True
            except AppError as error:
                self.assertEqual(error.http_status, 409)
                return False

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(publish, ids))
        self.assertEqual(sum(results), 1)
        self.assertEqual(len(self.service.list_rule_versions()), 1)

    def test_legacy_candidate_without_baseline_requires_review(self):
        candidate_id = self.candidate({"fingerprint": {"version": "v2"}})
        candidate_path = self.service._candidate_path(self.path, candidate_id)
        candidate = json.loads(candidate_path.read_text())
        candidate.pop("base_checksum")
        candidate_path.write_text(json.dumps(candidate))
        with self.assertRaises(AppError):
            self.service.publish_rule_change_candidate(candidate_id=candidate_id)

    def test_formatting_only_change_does_not_conflict(self):
        candidate_id = self.candidate({"fingerprint": {"version": "v2"}})
        self.path.write_text(
            json.dumps(json.loads(self.path.read_text()), indent=4, sort_keys=True)
        )
        self.service.publish_rule_change_candidate(candidate_id=candidate_id)
        self.assertEqual(
            json.loads(self.path.read_text())["fingerprint"]["version"], "v2"
        )
