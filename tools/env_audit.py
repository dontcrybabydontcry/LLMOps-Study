#!/usr/bin/env python3
"""Pre-flight hygiene checker for local LLM and service repositories.

Checks .gitignore coverage, scans text files for accidental secret literals,
verifies POSIX file permissions on sensitive files, and optionally probes
common localhost LLMOps ports.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import stat
import sys
from pathlib import Path
from typing import Iterable

SKIP_DIRS = {
    ".git",
    ".study-notes",
    "__pycache__",
    ".venv",
    "venv",
    ".pytest_cache",
    "node_modules",
}

MAX_FILE_BYTES = 512 * 1024

DEFAULT_PORTS = {
    11434: "Ollama",
    6333: "Qdrant",
    8000: "vLLM",
    4000: "LiteLLM",
    3000: "Grafana",
    9090: "Prometheus",
}

REQUIRED_GITIGNORE_GROUPS = {
    ".env": (".env", "*.env"),
    "*.pem": ("*.pem",),
    "*.key": ("*.key",),
}

PLACEHOLDER_MARKERS = (
    "your_key_here",
    "your-api-key",
    "your_api_key",
    "changeme",
    "change_me",
    "example",
    "placeholder",
    "replace_me",
    "xxx",
    "dummy",
    "test-key",
    "fake-key",
)

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("openai_like_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("github_pat", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    (
        "private_key_header",
        re.compile(r"-----BEGIN " + r"(?:(?:OPENSSH|RSA|EC|DSA) )?PRIVATE KEY-----"),
    ),
    (
        "env_api_key_assignment",
        re.compile(
            r"""^\s*(?:export\s+)?(OPENAI_API_KEY|ANTHROPIC_API_KEY|HF_TOKEN|API_KEY)\s*=\s*['"]?([^\s'"#]+)['"]?\s*$"""
        ),
    ),
]


def _is_placeholder(value: str) -> bool:
    low = value.lower()
    if any(marker in low for marker in PLACEHOLDER_MARKERS):
        return True
    if low.startswith("$") or low.startswith("<") and low.endswith(">"):
        return True
    if len(set(low)) <= 2 and len(low) >= 4:
        return True
    return False


def _is_sensitive_filename(name: str) -> bool:
    low = name.lower()
    if low == ".env.example":
        return False
    return (
        low == ".env"
        or low.startswith(".env.")
        or low.endswith(".pem")
        or low.endswith(".key")
    )


def _iter_files(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            yield Path(dirpath) / filename


def check_gitignore(root: Path) -> list[dict[str, str]]:
    """Verify .gitignore exists and covers common secret/env file patterns."""
    findings: list[dict[str, str]] = []
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        findings.append(
            {
                "check": "gitignore",
                "severity": "high",
                "path": ".gitignore",
                "message": "Missing .gitignore file; secrets such as .env could be committed.",
            }
        )
        return findings

    lines = []
    for raw in gitignore.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("!"):
            continue
        lines.append(stripped)

    for label, variants in REQUIRED_GITIGNORE_GROUPS.items():
        if not any(variant in lines for variant in variants):
            severity = "high" if label == ".env" else "medium"
            findings.append(
                {
                    "check": "gitignore",
                    "severity": severity,
                    "path": ".gitignore",
                    "message": f"Pattern '{label}' not found in .gitignore.",
                }
            )
    return findings


def scan_secrets(root: Path) -> list[dict[str, object]]:
    """Scan non-skipped text files under root for likely hardcoded secrets."""
    findings: list[dict[str, object]] = []
    for path in _iter_files(root):
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > MAX_FILE_BYTES:
            continue

        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw:
            continue

        text = raw.decode("utf-8", errors="ignore")
        rel = str(path.relative_to(root))

        for line_no, line in enumerate(text.splitlines(), start=1):
            for rule_name, regex in SECRET_PATTERNS:
                match = regex.search(line)
                if not match:
                    continue
                candidate = match.group(2) if rule_name == "env_api_key_assignment" else match.group(0)
                if rule_name != "private_key_header" and _is_placeholder(candidate):
                    continue
                findings.append(
                    {
                        "check": "secret_scan",
                        "severity": "high",
                        "path": rel,
                        "line": line_no,
                        "rule": rule_name,
                        "message": f"Possible secret matched rule '{rule_name}'.",
                    }
                )
    return findings


def check_file_permissions(root: Path) -> tuple[list[dict[str, str]], bool]:
    """Check POSIX group/other permissions on .env, .pem, and .key files.

    Returns (findings, skipped). On non-POSIX systems (Windows), returns ([], True).
    """
    if os.name != "posix":
        return [], True

    findings: list[dict[str, str]] = []
    for path in _iter_files(root):
        if not _is_sensitive_filename(path.name):
            continue
        try:
            mode = stat.S_IMODE(path.stat().st_mode)
        except OSError:
            continue
        if mode & 0o077:
            rel = str(path.relative_to(root))
            findings.append(
                {
                    "check": "permissions",
                    "severity": "medium",
                    "path": rel,
                    "message": f"Mode {oct(mode)} allows group/other access; run 'chmod 600 {rel}'.",
                }
            )
    return findings, False


def check_local_ports(
    ports: list[int] | None = None,
    host: str = "127.0.0.1",
    timeout: float = 0.25,
) -> list[dict[str, object]]:
    """Probe localhost TCP ports commonly used by self-hosted LLMOps services."""
    targets = ports if ports is not None else sorted(DEFAULT_PORTS.keys())
    results: list[dict[str, object]] = []
    for port in targets:
        service = DEFAULT_PORTS.get(port, "custom")
        is_open = False
        try:
            with socket.create_connection((host, port), timeout=timeout):
                is_open = True
        except OSError:
            is_open = False
        results.append(
            {
                "host": host,
                "port": port,
                "service": service,
                "open": is_open,
            }
        )
    return results


def run_audit(
    root: Path,
    scan_ports: bool = True,
    host: str = "127.0.0.1",
    timeout: float = 0.25,
) -> dict[str, object]:
    """Run all enabled hygiene checks and return a structured report."""
    findings: list[dict[str, object]] = []
    findings.extend(check_gitignore(root))
    findings.extend(scan_secrets(root))
    perm_findings, perm_skipped = check_file_permissions(root)
    findings.extend(perm_findings)

    port_results = check_local_ports(host=host, timeout=timeout) if scan_ports else []
    high_count = sum(1 for item in findings if item.get("severity") == "high")
    medium_count = sum(1 for item in findings if item.get("severity") == "medium")

    return {
        "root": str(root),
        "summary": {
            "total_findings": len(findings),
            "high": high_count,
            "medium": medium_count,
            "permissions_check_skipped": perm_skipped,
        },
        "findings": findings,
        "ports": port_results,
    }


def _format_text(report: dict[str, object]) -> str:
    lines: list[str] = []
    summary = report["summary"]
    assert isinstance(summary, dict)
    lines.append(f"Audit root: {report['root']}")
    lines.append(
        f"Findings: {summary['total_findings']} total "
        f"({summary['high']} high, {summary['medium']} medium)"
    )
    if summary.get("permissions_check_skipped"):
        lines.append("Permissions check: skipped (non-POSIX OS)")

    findings = report["findings"]
    assert isinstance(findings, list)
    if findings:
        lines.append("")
        lines.append("Issues:")
        for item in findings:
            loc = item["path"]
            if "line" in item:
                loc = f"{loc}:{item['line']}"
            lines.append(f"  [{item['severity'].upper()}] {loc} - {item['message']}")

    ports = report["ports"]
    assert isinstance(ports, list)
    if ports:
        lines.append("")
        lines.append("Local LLMOps ports:")
        for entry in ports:
            state = "OPEN" if entry["open"] else "closed"
            lines.append(
                f"  {entry['host']}:{entry['port']} ({entry['service']}): {state}"
            )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check repository hygiene, secrets, permissions, and local LLMOps ports."
    )
    parser.add_argument(
        "--path",
        default=".",
        help="Directory to audit (default: current directory).",
    )
    parser.add_argument(
        "--no-port-scan",
        action="store_true",
        help="Skip localhost TCP port checks.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Print report as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"Error: directory not found: {root}", file=sys.stderr)
        return 2

    report = run_audit(root=root, scan_ports=not args.no_port_scan)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(_format_text(report))

    summary = report["summary"]
    assert isinstance(summary, dict)
    return 1 if int(summary["high"]) > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
