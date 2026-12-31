#!/usr/bin/env python3
"""Zero-dependency self-test for scripts/ledger.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "ledger.py"
PYTHON = sys.executable

CLEAN_CONFIG = """\
brand_name: "Northwind Studio"

inboxes:
  facebook_comments_url: "https://business.facebook.com/latest/inbox/facebook"
  instagram_comments_url: "https://business.facebook.com/latest/inbox/instagram"

pinned_posts: []
scan_window_days: 7
report_language: "zh-CN"
policy_profile: "strict_ad_ops"

policy_overrides:
  delete_friendly_religious_greetings: true
  delete_standalone_short_negatives: true
  repeat_troll_block_threshold: 2
  dry_run_mode: false

authorized_product_facts:
  - "Free tier available"
"""

PLACEHOLDER_CONFIG = """\
brand_name: "<Your Brand>"

inboxes:
  facebook_comments_url: "<Business Suite → Inbox → Facebook comments URL>"
  instagram_comments_url: "<URL>"

policy_profile: "balanced_community"
policy_overrides:
  dry_run_mode: true
"""

DRY_RUN_CONFIG = """\
brand_name: "Northwind Studio"
inboxes:
  facebook_comments_url: "https://business.facebook.com/latest/inbox/facebook"
  instagram_comments_url: "https://business.facebook.com/latest/inbox/instagram"
policy_profile: "strict_ad_ops"
policy_overrides:
  dry_run_mode: true
"""


def run_ledger(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [PYTHON, str(SCRIPT), *args],
        check=False,
        capture_output=True,
        text=True,
    )


def append_deleted(
    ledger: Path,
    *,
    account_id: str,
    run_id: str,
    excerpt: str = "spam",
    timestamp: str = "2026-12-29T10:00:00+08:00",
) -> subprocess.CompletedProcess[str]:
    return run_ledger(
        "append",
        "--ledger",
        str(ledger),
        "--platform",
        "instagram",
        "--post-url",
        "https://example.com/p/1",
        "--account-name",
        "troll_user",
        "--account-id",
        account_id,
        "--category",
        "2-变体咒骂",
        "--excerpt",
        excerpt,
        "--action",
        "deleted",
        "--run-id",
        run_id,
        "--timestamp",
        timestamp,
    )


class LedgerSelfTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.ledger = self.root / "moderation-ledger.jsonl"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_same_run_id_three_deletes_count_as_one(self) -> None:
        account = "https://example.com/u/troll"
        for index in range(3):
            result = append_deleted(
                self.ledger,
                account_id=account,
                run_id="2026-12-29-am",
                excerpt=f"spam-{index}",
                timestamp=f"2026-12-29T10:0{index}:00+08:00",
            )
            self.assertEqual(result.returncode, 0, result.stderr)

        result = run_ledger(
            "check-repeat",
            "--ledger",
            str(self.ledger),
            "--account-id",
            account,
            "--threshold",
            "2",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["run_ids"], ["2026-12-29-am"])
        self.assertFalse(payload["should_block"])

    def test_two_distinct_run_ids_trigger_block(self) -> None:
        account = "https://example.com/u/troll"
        first = append_deleted(self.ledger, account_id=account, run_id="2026-12-29-am")
        second = append_deleted(
            self.ledger,
            account_id=account,
            run_id="2026-12-30-am",
            timestamp="2026-12-30T10:00:00+08:00",
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)

        result = run_ledger(
            "check-repeat",
            "--ledger",
            str(self.ledger),
            "--account-id",
            account,
            "--threshold",
            "2",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["count"], 2)
        self.assertEqual(payload["run_ids"], ["2026-12-29-am", "2026-12-30-am"])
        self.assertTrue(payload["should_block"])

    def test_blank_account_id_refuses_block(self) -> None:
        recorded = append_deleted(self.ledger, account_id="", run_id="2026-12-29-am")
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        recorded_again = append_deleted(
            self.ledger, account_id="   ", run_id="2026-12-30-am"
        )
        self.assertEqual(recorded_again.returncode, 0, recorded_again.stderr)

        for blank in ("", "   "):
            result = run_ledger(
                "check-repeat",
                "--ledger",
                str(self.ledger),
                "--account-id",
                blank,
                "--threshold",
                "2",
            )
            self.assertNotEqual(result.returncode, 0)
            payload = json.loads(result.stdout)
            self.assertFalse(payload["should_block"])
            self.assertEqual(payload["count"], 0)

    def test_dry_run_refuses_deleted_and_blocked(self) -> None:
        for action in ("deleted", "blocked"):
            result = run_ledger(
                "append",
                "--ledger",
                str(self.ledger),
                "--platform",
                "facebook",
                "--post-url",
                "https://example.com/p/1",
                "--account-name",
                "troll_user",
                "--account-id",
                "https://example.com/u/troll",
                "--category",
                "1-辱骂",
                "--excerpt",
                "abuse",
                "--action",
                action,
                "--run-id",
                "2026-12-29-am",
                "--timestamp",
                "2026-12-29T10:00:00+08:00",
                "--dry-run",
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("dry_run_mode refuses", result.stderr)
        self.assertFalse(self.ledger.exists())

        config_path = self.root / "config.yaml"
        config_path.write_text(DRY_RUN_CONFIG, encoding="utf-8")
        result = run_ledger(
            "append",
            "--ledger",
            str(self.ledger),
            "--platform",
            "facebook",
            "--post-url",
            "https://example.com/p/1",
            "--account-name",
            "troll_user",
            "--account-id",
            "https://example.com/u/troll",
            "--category",
            "1-辱骂",
            "--excerpt",
            "abuse",
            "--action",
            "deleted",
            "--run-id",
            "2026-12-29-am",
            "--timestamp",
            "2026-12-29T10:00:00+08:00",
            "--config",
            str(config_path),
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.ledger.exists())

    def test_corrupted_jsonl_errors_and_leaves_file_untouched(self) -> None:
        original = (
            '{"timestamp":"2026-12-29T10:00:00+08:00","platform":"instagram",'
            '"post_url":"https://example.com/p/1","account_name":"troll_user",'
            '"account_id_or_url":"https://example.com/u/troll","category":"2-变体咒骂",'
            '"excerpt":"spam","action":"deleted","run_id":"2026-12-29-am"}\n'
            "{this is not json\n"
        )
        self.ledger.write_text(original, encoding="utf-8")
        before = self.ledger.read_bytes()

        repeat = run_ledger(
            "check-repeat",
            "--ledger",
            str(self.ledger),
            "--account-id",
            "https://example.com/u/troll",
            "--threshold",
            "2",
        )
        self.assertNotEqual(repeat.returncode, 0)
        self.assertIn("corrupted JSONL", repeat.stderr)
        self.assertEqual(self.ledger.read_bytes(), before)

        summary = run_ledger(
            "summary",
            "--ledger",
            str(self.ledger),
            "--run-id",
            "2026-12-29-am",
        )
        self.assertNotEqual(summary.returncode, 0)
        self.assertEqual(self.ledger.read_bytes(), before)

        appended = append_deleted(
            self.ledger,
            account_id="https://example.com/u/troll",
            run_id="2026-12-30-am",
        )
        self.assertNotEqual(appended.returncode, 0)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_check_config_placeholders_and_clean_config(self) -> None:
        missing = run_ledger("check-config", str(self.root / "missing.yaml"))
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("not found", missing.stderr)

        dirty = self.root / "dirty.yaml"
        dirty.write_text(PLACEHOLDER_CONFIG, encoding="utf-8")
        dirty_result = run_ledger("check-config", str(dirty))
        self.assertNotEqual(dirty_result.returncode, 0)
        self.assertIn("policy_profile: balanced_community", dirty_result.stdout)
        self.assertIn("dry_run_mode: true", dirty_result.stdout)
        self.assertIn("<Your Brand>", dirty_result.stderr)
        self.assertIn("<Business Suite", dirty_result.stderr)
        self.assertIn("<URL>", dirty_result.stderr)

        clean = self.root / "clean.yaml"
        clean.write_text(CLEAN_CONFIG, encoding="utf-8")
        clean_result = run_ledger("check-config", str(clean))
        self.assertEqual(clean_result.returncode, 0, clean_result.stderr)
        self.assertIn("policy_profile: strict_ad_ops", clean_result.stdout)
        self.assertIn("dry_run_mode: false", clean_result.stdout)
        self.assertIn("config: ok", clean_result.stdout)

    def test_summary_counts_for_run_id(self) -> None:
        rows = [
            ("deleted", "2026-12-29-am", "https://example.com/u/a", "spam-a"),
            ("deleted", "2026-12-29-am", "https://example.com/u/b", "spam-b"),
            ("blocked", "2026-12-29-am", "https://example.com/u/a", "repeat"),
            ("block_unavailable", "2026-12-29-am", "https://example.com/u/c", "no-menu"),
            ("deleted", "2026-12-30-am", "https://example.com/u/a", "other-run"),
        ]
        for action, run_id, account_id, excerpt in rows:
            result = run_ledger(
                "append",
                "--ledger",
                str(self.ledger),
                "--platform",
                "instagram",
                "--post-url",
                "https://example.com/p/1",
                "--account-name",
                "user",
                "--account-id",
                account_id,
                "--category",
                "4-垃圾广告",
                "--excerpt",
                excerpt,
                "--action",
                action,
                "--run-id",
                run_id,
                "--timestamp",
                "2026-12-29T10:00:00+08:00",
            )
            self.assertEqual(result.returncode, 0, result.stderr)

        with self.ledger.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "timestamp": "not-a-timestamp",
                        "platform": "instagram",
                        "post_url": "https://example.com/p/1",
                        "account_name": "broken",
                        "account_id_or_url": "https://example.com/u/z",
                        "category": "1-辱骂",
                        "excerpt": "x",
                        "action": "deleted",
                        "run_id": "2026-12-29-am",
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

        result = run_ledger(
            "summary",
            "--ledger",
            str(self.ledger),
            "--run-id",
            "2026-12-29-am",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["deleted"], 2)
        self.assertEqual(payload["blocked"], 1)
        self.assertEqual(payload["block_unavailable"], 1)
        self.assertEqual(payload["anomalies"], 1)
        self.assertEqual(payload["records"], 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
