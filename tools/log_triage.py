#!/usr/bin/env python3
"""Lightweight log triage utility for Linux, Docker, and local LLM service logs.

Filters lines by severity level or regex pattern, strips variable tokens
(timestamps, IPs, hex IDs, numbers), and prints the most frequent error
signatures.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable

DEFAULT_LEVELS = ("ERROR", "CRITICAL", "FATAL")

LEVEL_ALIASES = {
    "WARN": "WARNING",
}

_TS_ISO = re.compile(
    r"^\s*\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?\s*"
)
_TS_SYSLOG = re.compile(
    r"^\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s*"
)
_IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_HEX_ID = re.compile(r"\b(?:0x)?[0-9a-fA-F]{8,}\b")
_STANDALONE_NUM = re.compile(r"\b\d+\b")
_SPACES = re.compile(r"\s+")


def _canonical_level(level: str) -> str:
    upper = level.strip().upper()
    return LEVEL_ALIASES.get(upper, upper)


def _detect_level(line: str, level_list: list[str]) -> str | None:
    upper = line.upper()
    for level in level_list:
        candidates = [level]
        if level == "WARNING":
            candidates.append("WARN")
        for candidate in candidates:
            if re.search(rf"\b{re.escape(candidate)}\b", upper):
                return level
    return None


def parse_lines(
    lines: Iterable[str],
    levels: list[str] | None = None,
    pattern: str | None = None,
    ignore_case: bool = True,
) -> list[tuple[str | None, str]]:
    """Filter log lines matching severity levels and/or an optional regex."""
    norm_levels = [_canonical_level(lvl) for lvl in levels] if levels else []
    flags = re.IGNORECASE if ignore_case else 0
    compiled = re.compile(pattern, flags) if pattern else None

    matched: list[tuple[str | None, str]] = []
    for raw in lines:
        line = raw.rstrip("\r\n")
        if not line:
            continue
        detected = _detect_level(line, norm_levels) if norm_levels else None
        if norm_levels and detected is None:
            continue
        if compiled is not None and compiled.search(line) is None:
            continue
        matched.append((detected, line))
    return matched


def normalize_message(line: str) -> str:
    """Replace timestamps, IPv4 addresses, hex IDs, and numbers for grouping."""
    text = _TS_ISO.sub("", line)
    text = _TS_SYSLOG.sub("", text)
    text = _IPV4.sub("<IP>", text)
    text = _HEX_ID.sub("<ID>", text)
    text = _STANDALONE_NUM.sub("<N>", text)
    text = _SPACES.sub(" ", text).strip()
    return text


def summarize(
    lines: Iterable[str],
    levels: list[str] | None = None,
    pattern: str | None = None,
    ignore_case: bool = True,
    top: int = 10,
) -> dict[str, object]:
    """Return counts and top recurring normalized error signatures."""
    all_lines = [line.rstrip("\r\n") for line in lines]
    active_levels = (
        [_canonical_level(lvl) for lvl in levels]
        if levels is not None
        else list(DEFAULT_LEVELS)
    )
    matched = parse_lines(
        all_lines,
        levels=active_levels if active_levels else None,
        pattern=pattern,
        ignore_case=ignore_case,
    )

    level_counts: Counter[str] = Counter()
    sig_counts: Counter[str] = Counter()
    for detected, line in matched:
        if detected:
            level_counts[detected] += 1
        sig_counts[normalize_message(line)] += 1

    top_signatures = [
        {"count": count, "signature": sig}
        for sig, count in sig_counts.most_common(max(0, top))
    ]
    return {
        "total_lines": len(all_lines),
        "matched_lines": len(matched),
        "levels": active_levels,
        "level_counts": dict(level_counts),
        "top_signatures": top_signatures,
    }


def _format_text(result: dict[str, object]) -> str:
    lines = [
        f"Lines scanned: {result['total_lines']}",
        f"Matched lines: {result['matched_lines']}",
    ]
    level_counts = result["level_counts"]
    assert isinstance(level_counts, dict)
    if level_counts:
        summary_parts = [f"{k}={v}" for k, v in sorted(level_counts.items())]
        lines.append("By level: " + ", ".join(summary_parts))

    top_sigs = result["top_signatures"]
    assert isinstance(top_sigs, list)
    if top_sigs:
        lines.append("")
        lines.append("Top signatures:")
        for item in top_sigs:
            lines.append(f"  {item['count']:>4}x  {item['signature']}")
    return "\n".join(lines)


def _read_input(target: str, tail: int | None) -> list[str]:
    if target == "-":
        raw_lines = sys.stdin.read().splitlines()
    else:
        path = Path(target)
        if not path.is_file():
            raise FileNotFoundError(f"Log file not found: {path}")
        raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if tail is not None and tail >= 0:
        return raw_lines[-tail:] if tail > 0 else []
    return raw_lines


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Filter and group recurring errors in service logs."
    )
    parser.add_argument(
        "file",
        help="Path to log file, or '-' to read from stdin.",
    )
    parser.add_argument(
        "--levels",
        default=",".join(DEFAULT_LEVELS),
        help="Comma-separated severity levels (default: ERROR,CRITICAL,FATAL). Use '' for all lines.",
    )
    parser.add_argument(
        "--pattern",
        default=None,
        help="Optional regex pattern to filter matching lines.",
    )
    parser.add_argument(
        "--case-sensitive",
        action="store_true",
        help="Match --pattern with case sensitivity.",
    )
    parser.add_argument(
        "--tail",
        type=int,
        default=None,
        help="Inspect only the last N lines.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of top recurring signatures to show (default: 10).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Print summary as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        lines = _read_input(args.file, args.tail)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    levels = [part.strip() for part in args.levels.split(",") if part.strip()]
    try:
        result = summarize(
            lines=lines,
            levels=levels,
            pattern=args.pattern,
            ignore_case=not args.case_sensitive,
            top=args.top,
        )
    except re.error as exc:
        print(f"Error: invalid regex pattern: {exc}", file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        print(_format_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
