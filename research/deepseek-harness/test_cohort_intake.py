import json
import random
import re
import unittest
from unittest.mock import patch

import cohort_intake

HEADER = (
    "id|pull_request_url|path|original_line|original_commit_id|commit_id|"
    "created_at|reviewer\n"
)


def row(comment_id, pr, original_sha, *, path="src/a.py", line=10,
        commit_sha=None, reviewer="chatgpt-codex-connector[bot]",
        created_at="2026-12-01T00:00:00Z"):
    return (
        f"{comment_id}|https://api.github.com/repos/TeaShaman-cyber/"
        f"theseus-dreaming-worker/pulls/{pr}|{path}|{line}|{original_sha}|"
        f"{commit_sha or original_sha}|{created_at}|{reviewer}\n"
    )


class CohortIntakeTests(unittest.TestCase):
    def test_query_is_metadata_only(self):
        query = cohort_intake.build_query(200)
        self.assertIsNone(re.search(r"\bbody\b", query, flags=re.IGNORECASE))
        self.assertIn("in_reply_to_id IS NULL", query)
        self.assertIn("chatgpt-codex-connector[bot]", query)
        self.assertIn("coderabbitai[bot]", query)

    def test_manifest_groups_same_revision_and_excludes_calibration_prs(self):
        sha = "a" * 40
        text = HEADER
        text += row(1, 200, sha, path="src/a.py", line=10)
        text += row(
            2, 200, sha, path="src/b.ts", line=20,
            reviewer="coderabbitai[bot]", created_at="2026-12-01T00:01:00Z"
        )
        text += row(3, 138, "b" * 40)
        manifest = cohort_intake.manifest_from_results(
            text, query=cohort_intake.build_query(200),
            observed_at="2026-12-10T12:00:00Z",
            excluded_prs={123, 138},
            cli_version="posthog-cli 0.20.2",
        )
        self.assertEqual(len(manifest["candidates"]), 1)
        candidate = manifest["candidates"][0]
        self.assertEqual(candidate["pr_number"], 200)
        self.assertEqual(candidate["comment_ids"], [1, 2])
        self.assertEqual(candidate["paths"], ["src/a.py", "src/b.ts"])
        self.assertEqual(
            candidate["reviewers"],
            ["chatgpt-codex-connector[bot]", "coderabbitai[bot]"],
        )
        self.assertFalse(manifest["source"]["finding_bodies_included"])
        self.assertEqual(manifest["excluded_prs"], [123, 138])

    def test_candidate_order_is_stable_under_input_reordering(self):
        rows = [
            row(1, 201, "1" * 40),
            row(2, 202, "2" * 40),
            row(3, 203, "3" * 40),
        ]
        first = cohort_intake.manifest_from_results(
            HEADER + "".join(rows), query="q", observed_at="t",
            excluded_prs=set(), cli_version="v"
        )
        random.Random(7).shuffle(rows)
        second = cohort_intake.manifest_from_results(
            HEADER + "".join(rows), query="q", observed_at="t",
            excluded_prs=set(), cli_version="v"
        )
        self.assertEqual(first["candidates"], second["candidates"])

    def test_rejects_body_column_even_if_upstream_query_changes(self):
        with self.assertRaisesRegex(ValueError, "BODY_COLUMN_FORBIDDEN"):
            cohort_intake.manifest_from_results(
                HEADER.rstrip("\n") + "|body\n" +
                row(1, 200, "a" * 40).rstrip("\n") + "|hidden finding\n",
                query="q", observed_at="t", excluded_prs=set(), cli_version="v"
            )

    def test_rejects_invalid_exact_identity(self):
        with self.assertRaisesRegex(ValueError, "ORIGINAL_SHA"):
            cohort_intake.manifest_from_results(
                HEADER + row(1, 200, "not-a-sha"),
                query="q", observed_at="t", excluded_prs=set(), cli_version="v"
            )
        bad_url = HEADER + (
            "1|https://example.invalid/pr/1|x.py|1|" + "a" * 40 + "|" +
            "a" * 40 + "|2026-12-01T00:00:00Z|chatgpt-codex-connector[bot]\n"
        )
        with self.assertRaisesRegex(ValueError, "PR_URL"):
            cohort_intake.manifest_from_results(
                bad_url, query="q", observed_at="t",
                excluded_prs=set(), cli_version="v"
            )

    def test_live_runner_uses_governed_cli_json_envelope(self):
        fake = json.dumps({"results": HEADER + row(1, 200, "a" * 40)})
        completed = type("P", (), {"returncode": 0, "stdout": fake, "stderr": ""})()
        with patch("cohort_intake.subprocess.run", return_value=completed) as run:
            results = cohort_intake.run_posthog("SELECT fixture")
        self.assertTrue(results.startswith("id|"))
        args = run.call_args.args[0]
        self.assertEqual(
            args[:5],
            [cohort_intake.GOVERNED_CLI, "api", "call", "--json", "execute-sql"],
        )

    def test_cli_contract_has_no_runtime_path_overrides(self):
        import subprocess
        import sys

        proc = subprocess.run(
            [sys.executable, "cohort_intake.py", "--help"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertNotIn("--posthog-cli", proc.stdout)
        self.assertNotIn("--output", proc.stdout)

    def test_live_runner_does_not_echo_failure_body(self):
        completed = type(
            "P", (), {
                "returncode": 1,
                "stdout": "",
                "stderr": "Authorization: secret diagnostic",
            }
        )()
        with (
            patch("cohort_intake.subprocess.run", return_value=completed),
            self.assertRaisesRegex(RuntimeError, "^POSTHOG_QUERY_FAILED$"),
        ):
            cohort_intake.run_posthog("SELECT fixture")


if __name__ == "__main__":
    unittest.main()
