"""Metadata-only PostHog intake for the DeepSeek held-out reviewer cohort (#39).

PostHog is a discovery index only. This module deliberately never requests
historical review bodies. GitHub exact identities and deterministic witnesses
remain the authority for candidate qualification.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = "theseus-reviewer-cohort-pool-v1"
PROJECT_ID = 649512
SOURCE_TABLE = (
    "dreamingworkergithub_teashaman-cyber_theseus-dreaming-worker"
    "__pull_request_comments"
)
ALLOWED_REVIEWERS = (
    "chatgpt-codex-connector[bot]",
    "coderabbitai[bot]",
)
DEFAULT_EXCLUDED_PRS = frozenset({123, 138})
EXPECTED_COLUMNS = (
    "id",
    "pull_request_url",
    "path",
    "original_line",
    "original_commit_id",
    "commit_id",
    "created_at",
    "reviewer",
)
PR_URL = re.compile(
    r"^https://api\.github\.com/repos/([^/]+/[^/]+)/pulls/([1-9][0-9]*)$"
)
SHA40 = re.compile(r"^[0-9a-f]{40}$")


def build_query(row_limit: int = 500) -> str:
    if type(row_limit) is not int or not 1 <= row_limit <= 5000:
        raise ValueError("ROW_LIMIT")
    reviewers = ", ".join(repr(value) for value in ALLOWED_REVIEWERS)
    tick = chr(96)
    return (
        "SELECT\n"
        "  id,\n"
        "  pull_request_url,\n"
        "  path,\n"
        "  original_line,\n"
        "  original_commit_id,\n"
        "  commit_id,\n"
        "  created_at,\n"
        "  JSONExtractString(user, 'login') AS reviewer\n"
        f"FROM {tick}{SOURCE_TABLE}{tick}\n"
        "WHERE in_reply_to_id IS NULL\n"
        "  AND original_commit_id IS NOT NULL\n"
        f"  AND JSONExtractString(user, 'login') IN ({reviewers})\n"
        "ORDER BY created_at DESC, id DESC\n"
        f"LIMIT {row_limit}"
    )


def _int(value: str, code: str, *, allow_empty: bool = False) -> int | None:
    if allow_empty and value == "":
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(code) from None
    if parsed < 1:
        raise ValueError(code)
    return parsed


def _normalize_row(row: dict[str, str]) -> dict:
    if row.get(None):
        raise ValueError("TSV_SHAPE")
    if set(row) != set(EXPECTED_COLUMNS):
        raise ValueError("TSV_COLUMNS")

    match = PR_URL.fullmatch(row["pull_request_url"])
    if not match:
        raise ValueError("PR_URL")
    repo, pr_text = match.groups()
    pr_number = int(pr_text)

    original_sha = row["original_commit_id"]
    if not SHA40.fullmatch(original_sha):
        raise ValueError("ORIGINAL_SHA")
    commit_sha = row["commit_id"]
    if commit_sha and not SHA40.fullmatch(commit_sha):
        raise ValueError("COMMENT_SHA")

    reviewer = row["reviewer"]
    if reviewer not in ALLOWED_REVIEWERS:
        raise ValueError("REVIEWER")
    path = row["path"]
    if not path or "\n" in path or "\r" in path:
        raise ValueError("PATH")
    created_at = row["created_at"]
    if not created_at or "\n" in created_at or "\r" in created_at:
        raise ValueError("CREATED_AT")

    return {
        "comment_id": _int(row["id"], "COMMENT_ID"),
        "repo": repo,
        "pr_number": pr_number,
        "original_commit_id": original_sha,
        "comment_commit_id": commit_sha or None,
        "path": path,
        "original_line": _int(row["original_line"], "ORIGINAL_LINE", allow_empty=True),
        "reviewer": reviewer,
        "created_at": created_at,
    }


def parse_results(results: str) -> list[dict]:
    if not isinstance(results, str) or not results.strip():
        raise ValueError("RESULTS_EMPTY")
    reader = csv.DictReader(io.StringIO(results), delimiter="|")
    if reader.fieldnames is None:
        raise ValueError("TSV_COLUMNS")
    if "body" in {name.lower() for name in reader.fieldnames if isinstance(name, str)}:
        raise ValueError("BODY_COLUMN_FORBIDDEN")
    if tuple(reader.fieldnames) != EXPECTED_COLUMNS:
        raise ValueError("TSV_COLUMNS")
    return [_normalize_row(dict(row)) for row in reader]


def _selection_hash(repo: str, pr_number: int, original_sha: str) -> str:
    raw = f"{SCHEMA}\0{repo}\0{pr_number}\0{original_sha}".encode()
    return hashlib.sha256(raw).hexdigest()


def group_candidates(rows: Iterable[dict], excluded_prs: set[int]) -> list[dict]:
    grouped: dict[tuple[str, int, str], list[dict]] = {}
    for row in rows:
        if row["pr_number"] in excluded_prs:
            continue
        key = (row["repo"], row["pr_number"], row["original_commit_id"])
        grouped.setdefault(key, []).append(row)

    candidates = []
    for (repo, pr_number, original_sha), comments in grouped.items():
        comments = sorted(comments, key=lambda x: (x["created_at"], x["comment_id"]))
        locations = sorted(
            {
                (comment["path"], comment["original_line"])
                for comment in comments
            },
            key=lambda item: (item[0], -1 if item[1] is None else item[1]),
        )
        candidates.append(
            {
                "repo": repo,
                "pr_number": pr_number,
                "original_commit_id": original_sha,
                "selection_hash": _selection_hash(repo, pr_number, original_sha),
                "comment_count": len(comments),
                "comment_ids": sorted(comment["comment_id"] for comment in comments),
                "reviewers": sorted({comment["reviewer"] for comment in comments}),
                "paths": sorted({comment["path"] for comment in comments}),
                "locations": [
                    {"path": path, "original_line": line}
                    for path, line in locations
                ],
                "comment_commit_ids": sorted(
                    {
                        comment["comment_commit_id"]
                        for comment in comments
                        if comment["comment_commit_id"] is not None
                    }
                ),
                "first_review_at": comments[0]["created_at"],
                "last_review_at": comments[-1]["created_at"],
            }
        )
    candidates.sort(
        key=lambda item: (
            item["selection_hash"],
            item["repo"],
            item["pr_number"],
            item["original_commit_id"],
        )
    )
    return candidates


def manifest_from_results(
    results: str,
    *,
    query: str,
    observed_at: str,
    excluded_prs: set[int],
    cli_version: str,
) -> dict:
    rows = parse_results(results)
    candidates = group_candidates(rows, excluded_prs)
    stable_candidates = json.dumps(
        candidates, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()
    return {
        "schema": SCHEMA,
        "observed_at": observed_at,
        "source": {
            "kind": "posthog-warehouse-index",
            "project_id": PROJECT_ID,
            "table": SOURCE_TABLE,
            "posthog_cli_version": cli_version,
            "finding_bodies_included": False,
            "authority": "discovery-only",
        },
        "query_sha256": hashlib.sha256(query.encode()).hexdigest(),
        "excluded_prs": sorted(excluded_prs),
        "row_count": len(rows),
        "candidate_count": len(candidates),
        "candidate_pool_sha256": hashlib.sha256(stable_candidates).hexdigest(),
        "candidates": candidates,
    }


def run_posthog(cli: str, query: str) -> str:
    payload = json.dumps(
        {
            "query": query,
            "truncate": False,
            "context": (
                "governed catalog consulted: no match; metadata-only reviewer "
                "candidate intake for research #39; historical finding body "
                "deliberately excluded."
            ),
        },
        separators=(",", ":"),
    )
    proc = subprocess.run(
        [cli, "api", "call", "--json", "execute-sql", payload],
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError("POSTHOG_QUERY_FAILED")
    try:
        envelope = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise RuntimeError("POSTHOG_RESPONSE_INVALID") from None
    results = envelope.get("results")
    if not isinstance(results, str):
        # External protocol/envelope failure, not a caller type error.
        raise RuntimeError("POSTHOG_RESULTS_INVALID")  # noqa: TRY004
    return results


def read_cli_version(cli: str) -> str:
    proc = subprocess.run(
        [cli, "--version"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError("POSTHOG_CLI_VERSION_FAILED")
    version = proc.stdout.strip()
    if not version.startswith("posthog-cli "):
        raise RuntimeError("POSTHOG_CLI_VERSION_INVALID")
    return version


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_text(raw)
    tmp.replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a metadata-only reviewer candidate pool from PostHog."
    )
    parser.add_argument(
        "--posthog-cli",
        default=str(Path.home() / ".local/bin/posthog-cli"),
        help="Governed PostHog CLI launcher.",
    )
    parser.add_argument("--row-limit", type=int, default=500)
    parser.add_argument(
        "--exclude-pr",
        type=int,
        action="append",
        default=[],
        help="Additional Dreaming Worker PR number to exclude.",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)

    excluded = set(DEFAULT_EXCLUDED_PRS)
    excluded.update(args.exclude_pr)
    query = build_query(args.row_limit)
    results = run_posthog(args.posthog_cli, query)
    observed_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    manifest = manifest_from_results(
        results,
        query=query,
        observed_at=observed_at,
        excluded_prs=excluded,
        cli_version=read_cli_version(args.posthog_cli),
    )
    if args.output:
        _write_json(args.output, manifest)
    else:
        print(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
