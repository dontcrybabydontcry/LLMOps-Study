"""Tests for tools/log_triage.py."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tools import log_triage

SAMPLE_LINES = [
    "2026-12-22 10:00:01 INFO server started",
    "2026-12-22 10:00:05 WARN slow query from 10.0.0.2 id=deadbeef99",
    "2026-12-22 10:01:00 ERROR connection refused to 10.0.0.5:6333 attempt 1",
    "2026-12-22 10:01:05 ERROR connection refused to 10.0.0.9:6333 attempt 2",
    "2026-12-22 10:02:00 CRITICAL disk full on node 3",
]


class TestLogTriage(unittest.TestCase):
    def test_summarize_groups_normalized_errors(self) -> None:
        result = log_triage.summarize(SAMPLE_LINES, top=5)
        self.assertEqual(result["total_lines"], 5)
        self.assertEqual(result["matched_lines"], 3)
        self.assertEqual(result["level_counts"], {"ERROR": 2, "CRITICAL": 1})
        top_sig = result["top_signatures"][0]
        self.assertEqual(top_sig["count"], 2)
        self.assertIn("<IP>", top_sig["signature"])

    def test_case_sensitive_vs_insensitive_pattern(self) -> None:
        insensitive = log_triage.parse_lines(
            SAMPLE_LINES,
            levels=["ERROR"],
            pattern="CONNECTION",
            ignore_case=True,
        )
        sensitive = log_triage.parse_lines(
            SAMPLE_LINES,
            levels=["ERROR"],
            pattern="CONNECTION",
            ignore_case=False,
        )
        self.assertEqual(len(insensitive), 2)
        self.assertEqual(len(sensitive), 0)

    def test_warn_alias_matches_warning(self) -> None:
        matched = log_triage.parse_lines(SAMPLE_LINES, levels=["WARNING"])
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0][0], "WARNING")

    def test_cli_tail_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_file = Path(tmp) / "app.log"
            log_file.write_text("\n".join(SAMPLE_LINES) + "\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = log_triage.main([str(log_file), "--tail", "2", "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["total_lines"], 2)
            self.assertEqual(payload["matched_lines"], 2)


if __name__ == "__main__":
    unittest.main()
