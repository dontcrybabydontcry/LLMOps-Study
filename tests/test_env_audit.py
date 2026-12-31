"""Tests for tools/env_audit.py."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tools import env_audit


class TestEnvAudit(unittest.TestCase):
    def test_gitignore_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = env_audit.check_gitignore(Path(tmp))
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0]["severity"], "high")
            self.assertEqual(findings[0]["path"], ".gitignore")

    def test_gitignore_complete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".gitignore").write_text(".env\n*.pem\n*.key\n", encoding="utf-8")
            findings = env_audit.check_gitignore(root)
            self.assertEqual(findings, [])

    def test_gitignore_missing_key_pattern(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".gitignore").write_text(".env\n", encoding="utf-8")
            findings = env_audit.check_gitignore(root)
            self.assertEqual(len(findings), 2)
            self.assertTrue(all(f["severity"] == "medium" for f in findings))

    def test_scan_secrets_catches_real_patterns_and_ignores_placeholders(self) -> None:
        fake_openai = "sk-" + "A1b2C3d4E5f6G7h8I9j0K1l2"
        fake_priv_hdr = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bad.txt").write_text(
                f"token={fake_openai}\n{fake_priv_hdr}\n",
                encoding="utf-8",
            )
            (root / "ok.env.example").write_text(
                "OPENAI_API_KEY=your_key_here\nHF_TOKEN=<paste_token>\n",
                encoding="utf-8",
            )
            findings = env_audit.scan_secrets(root)
            rules = {f["rule"] for f in findings}
            paths = {f["path"] for f in findings}
            self.assertIn("openai_like_key", rules)
            self.assertIn("private_key_header", rules)
            self.assertEqual(paths, {"bad.txt"})

    def test_cli_json_and_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".gitignore").write_text(".env\n*.pem\n*.key\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = env_audit.main(["--path", str(root), "--no-port-scan", "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["summary"]["high"], 0)
            self.assertEqual(payload["ports"], [])

        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = env_audit.main(["--path", tmp, "--no-port-scan"])
            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
