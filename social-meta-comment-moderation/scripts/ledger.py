#!/usr/bin/env python3
"""Zero-dependency ledger and config validator for social-meta-comment-moderation.

Pure Python 3 standard library. Subcommands:
  check-config, append, check-repeat, summary
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REQUIRED_LEDGER_FIELDS = (
    "timestamp",
    "platform",
    "post_url",
    "account_name",
    "account_id_or_url",
    "category",
    "excerpt",
    "action",
    "run_id",
)
VALID_ACTIONS = ("deleted", "blocked", "block_unavailable")
DRY_RUN_FORBIDDEN_ACTIONS = ("deleted", "blocked")
PLACEHOLDER_PATTERNS = (
    re.compile(r"<Your Brand>", re.IGNORECASE),
    re.compile(r"<Business Suite[^>]*>", re.IGNORECASE),
    re.compile(r"<URL>", re.IGNORECASE),
    re.compile(r"<Optional URL>", re.IGNORECASE),
)
ISO8601_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)


class LedgerError(Exception):
    """User-facing ledger or config error."""


def eprint(message: str) -> None:
    print(message, file=sys.stderr)


def strip_yaml_comment(line: str) -> str:
    in_single = False
    in_double = False
    for index, char in enumerate(line):
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif char == "#" and not in_single and not in_double:
            if index == 0 or line[index - 1].isspace():
                return line[:index].rstrip()
    return line.rstrip()


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def parse_bool(value: str) -> bool | None:
    lowered = unquote(value).strip().lower()
    if lowered in ("true", "yes", "on", "1"):
        return True
    if lowered in ("false", "no", "off", "0"):
        return False
    return None


def parse_simple_yaml(text: str) -> dict[str, Any]:
    """Parse the small YAML subset used by config.example.yaml."""
    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]
    pending_list_key: str | None = None

    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        line = strip_yaml_comment(raw)
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        content = line.strip()

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if content.startswith("- "):
            item = unquote(content[2:])
            if isinstance(parent, list):
                parent.append(item)
            elif pending_list_key is not None and isinstance(parent, dict):
                current = parent.setdefault(pending_list_key, [])
                if isinstance(current, list):
                    current.append(item)
            continue

        if ":" not in content:
            continue
        key, _, rest = content.partition(":")
        key = key.strip()
        rest = rest.strip()
        pending_list_key = None

        if rest == "":
            nested: dict[str, Any] = {}
            if isinstance(parent, dict):
                parent[key] = nested
                stack.append((indent, nested))
                pending_list_key = key
            continue

        if rest == "[]":
            if isinstance(parent, dict):
                parent[key] = []
            continue

        if isinstance(parent, dict):
            bool_value = parse_bool(rest)
            parent[key] = bool_value if bool_value is not None else unquote(rest)

    return root


def find_placeholders(text: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        line = strip_yaml_comment(raw)
        for pattern in PLACEHOLDER_PATTERNS:
            for match in pattern.finditer(line):
                token = match.group(0)
                if token not in seen:
                    seen.add(token)
                    found.append(token)
        for match in re.finditer(r"<[^>\n]+>", line):
            token = match.group(0)
            if token not in seen:
                seen.add(token)
                found.append(token)
    return found


def effective_policy_profile(config: dict[str, Any]) -> str:
    value = config.get("policy_profile")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return "strict_ad_ops"


def effective_dry_run_mode(config: dict[str, Any]) -> bool:
    overrides = config.get("policy_overrides")
    if isinstance(overrides, dict) and "dry_run_mode" in overrides:
        value = overrides["dry_run_mode"]
        if isinstance(value, bool):
            return value
        parsed = parse_bool(str(value))
        if parsed is not None:
            return parsed
    if "dry_run_mode" in config:
        value = config["dry_run_mode"]
        if isinstance(value, bool):
            return value
        parsed = parse_bool(str(value))
        if parsed is not None:
            return parsed
    return True


def load_config(path: Path) -> tuple[str, dict[str, Any]]:
    if not path.is_file():
        raise LedgerError(f"config file not found: {path}")
    text = path.read_text(encoding="utf-8")
    return text, parse_simple_yaml(text)


def parse_iso8601(value: str) -> str:
    candidate = value.strip()
    if not ISO8601_RE.match(candidate):
        raise LedgerError(
            f"timestamp must be ISO-8601 with timezone, got: {value!r}"
        )
    normalized = candidate[:-1] + "+00:00" if candidate.endswith("Z") else candidate
    try:
        datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise LedgerError(f"invalid ISO-8601 timestamp: {value!r}") from exc
    return candidate


def now_iso8601() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def require_nonempty(name: str, value: str | None) -> str:
    if value is None or not str(value).strip():
        raise LedgerError(f"missing required field: {name}")
    return str(value).strip()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    if not path.is_file():
        raise LedgerError(f"ledger path is not a file: {path}")
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise LedgerError(
                    f"corrupted JSONL at {path}:{line_no}: {exc.msg}"
                ) from exc
            if not isinstance(payload, dict):
                raise LedgerError(
                    f"corrupted JSONL at {path}:{line_no}: expected a JSON object"
                )
            records.append(payload)
    return records


def atomic_append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_bytes() if path.exists() else b""
    if existing and not existing.endswith(b"\n"):
        existing += b"\n"
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(existing)
            handle.write(line.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def cmd_check_config(args: argparse.Namespace) -> int:
    path = Path(args.config)
    try:
        text, config = load_config(path)
    except LedgerError as exc:
        eprint(f"error: {exc}")
        return 1

    profile = effective_policy_profile(config)
    dry_run = effective_dry_run_mode(config)
    print(f"policy_profile: {profile}")
    print(f"dry_run_mode: {str(dry_run).lower()}")

    placeholders = find_placeholders(text)
    if placeholders:
        eprint("error: unreplaced placeholders remain in config:")
        for token in placeholders:
            eprint(f"  - {token}")
        return 1
    print("config: ok")
    return 0


def cmd_append(args: argparse.Namespace) -> int:
    try:
        timestamp = parse_iso8601(args.timestamp) if args.timestamp else now_iso8601()
        platform = require_nonempty("platform", args.platform)
        post_url = require_nonempty("post_url", args.post_url)
        account_name = require_nonempty("account_name", args.account_name)
        category = require_nonempty("category", args.category)
        excerpt = require_nonempty("excerpt", args.excerpt)
        action = require_nonempty("action", args.action)
        run_id = require_nonempty("run_id", args.run_id)
        if action not in VALID_ACTIONS:
            raise LedgerError(
                f"action must be one of {', '.join(VALID_ACTIONS)}, got: {action!r}"
            )

        dry_run = bool(args.dry_run)
        if args.config:
            _, config = load_config(Path(args.config))
            dry_run = dry_run or effective_dry_run_mode(config)
        if dry_run and action in DRY_RUN_FORBIDDEN_ACTIONS:
            raise LedgerError(
                f"dry_run_mode refuses writing action {action!r}; "
                "do not record deleted/blocked during Dry-Run"
            )

        account_id = "" if args.account_id is None else str(args.account_id).strip()
        record = {
            "timestamp": timestamp,
            "platform": platform,
            "post_url": post_url,
            "account_name": account_name,
            "account_id_or_url": account_id,
            "category": category,
            "excerpt": excerpt,
            "action": action,
            "run_id": run_id,
        }
        ledger_path = Path(args.ledger)
        if ledger_path.exists():
            read_jsonl(ledger_path)
        atomic_append_jsonl(ledger_path, record)
    except LedgerError as exc:
        eprint(f"error: {exc}")
        return 1
    print(json.dumps(record, ensure_ascii=False))
    return 0


def cmd_check_repeat(args: argparse.Namespace) -> int:
    account_id = "" if args.account_id is None else str(args.account_id)
    threshold = int(args.threshold)
    if threshold < 1:
        eprint("error: threshold must be >= 1")
        return 1

    if not account_id.strip():
        payload = {
            "account_id": account_id,
            "run_ids": [],
            "count": 0,
            "threshold": threshold,
            "should_block": False,
            "error": "account_id is empty or whitespace; refusing to trigger block",
        }
        print(json.dumps(payload, ensure_ascii=False))
        eprint("error: blank account_id refuses to trigger block")
        return 1

    try:
        records = read_jsonl(Path(args.ledger))
    except LedgerError as exc:
        eprint(f"error: {exc}")
        return 1

    target = account_id.strip()
    run_ids: list[str] = []
    seen: set[str] = set()
    for record in records:
        if str(record.get("action", "")).strip() != "deleted":
            continue
        recorded_id = str(record.get("account_id_or_url", "")).strip()
        if not recorded_id or recorded_id != target:
            continue
        run_id = str(record.get("run_id", "")).strip()
        if not run_id or run_id in seen:
            continue
        seen.add(run_id)
        run_ids.append(run_id)

    payload = {
        "account_id": target,
        "run_ids": run_ids,
        "count": len(run_ids),
        "threshold": threshold,
        "should_block": len(run_ids) >= threshold,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    run_id = require_nonempty_or_error("run_id", args.run_id)
    if run_id is None:
        return 1
    try:
        records = read_jsonl(Path(args.ledger))
    except LedgerError as exc:
        eprint(f"error: {exc}")
        return 1

    deleted = 0
    blocked = 0
    block_unavailable = 0
    anomalies: list[dict[str, Any]] = []
    matched = 0

    for index, record in enumerate(records, start=1):
        if str(record.get("run_id", "")).strip() != run_id:
            continue
        matched += 1
        missing = [
            field
            for field in REQUIRED_LEDGER_FIELDS
            if field not in record or record.get(field) is None
        ]
        action = str(record.get("action", "")).strip()
        timestamp = str(record.get("timestamp", "")).strip()
        issues: list[str] = []
        if missing:
            issues.append("missing fields: " + ", ".join(missing))
        if action and action not in VALID_ACTIONS:
            issues.append(f"unknown action: {action}")
        if timestamp:
            try:
                parse_iso8601(timestamp)
            except LedgerError:
                issues.append("invalid timestamp")
        if issues:
            anomalies.append({"index": index, "issues": issues, "record": record})
            continue
        if action == "deleted":
            deleted += 1
        elif action == "blocked":
            blocked += 1
        elif action == "block_unavailable":
            block_unavailable += 1

    payload = {
        "run_id": run_id,
        "records": matched,
        "deleted": deleted,
        "blocked": blocked,
        "block_unavailable": block_unavailable,
        "anomalies": len(anomalies),
        "anomaly_details": anomalies,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def require_nonempty_or_error(name: str, value: str | None) -> str | None:
    try:
        return require_nonempty(name, value)
    except LedgerError as exc:
        eprint(f"error: {exc}")
        return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic ledger and config helper (stdlib only)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check-config", help="Validate config placeholders and print effective policy")
    check.add_argument("config", help="Path to config.yaml")
    check.set_defaults(func=cmd_check_config)

    append = sub.add_parser("append", help="Validate and atomically append one JSONL ledger line")
    append.add_argument("--ledger", required=True)
    append.add_argument("--platform", required=True)
    append.add_argument("--post-url", required=True)
    append.add_argument("--account-name", required=True)
    append.add_argument("--account-id", required=True)
    append.add_argument("--category", required=True)
    append.add_argument("--excerpt", required=True)
    append.add_argument("--action", required=True)
    append.add_argument("--run-id", required=True)
    append.add_argument("--timestamp")
    append.add_argument("--dry-run", action="store_true")
    append.add_argument("--config", help="Optional config.yaml; dry_run_mode true refuses deleted/blocked")
    append.set_defaults(func=cmd_append)

    repeat = sub.add_parser("check-repeat", help="Count distinct deleted run_ids for one account")
    repeat.add_argument("--ledger", required=True)
    repeat.add_argument("--account-id", required=True)
    repeat.add_argument("--threshold", type=int, default=2)
    repeat.set_defaults(func=cmd_check_repeat)

    summary = sub.add_parser("summary", help="Aggregate one run_id for the inspection report")
    summary.add_argument("--ledger", required=True)
    summary.add_argument("--run-id", required=True)
    summary.set_defaults(func=cmd_summary)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
