import itertools
import unittest

from usage import audit_usage


class AuditTests(unittest.TestCase):
    def test_partitions(self):
        for prompt in range(21):
            for read in range(prompt + 1):
                for write in range(prompt - read + 1):
                    raw = {
                        "prompt_tokens": prompt,
                        "completion_tokens": 7,
                        "prompt_cache_hit_tokens": read,
                        "cache_write_tokens": write,
                        "total_tokens": prompt + 7,
                    }
                    result = audit_usage(raw, "chat")
                    self.assertEqual(result.status, "valid")
                    self.assertEqual(result.uncached, prompt - read - write)
                    self.assertEqual(result.prompt, prompt)
                    self.assertEqual(result.raw, raw)

    def test_presence(self):
        missing = audit_usage({"prompt_tokens": 10, "completion_tokens": 2}, "chat")
        zero = audit_usage(
            {
                "prompt_tokens": 10,
                "completion_tokens": 2,
                "prompt_cache_hit_tokens": 0,
                "cache_write_tokens": 0,
            },
            "chat",
        )
        self.assertEqual(
            (missing.status, missing.read, missing.uncached), ("partial", None, None)
        )
        self.assertEqual((zero.status, zero.read, zero.uncached), ("valid", 0, 10))
        self.assertEqual(audit_usage({}, "chat").status, "partial")

    def test_inconsistent(self):
        for raw in [
            {"prompt_tokens": 10, "prompt_cache_hit_tokens": 12},
            {
                "prompt_tokens": 10,
                "prompt_cache_hit_tokens": 7,
                "cache_write_tokens": 4,
            },
            {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 11},
            {
                "prompt_tokens": 10,
                "prompt_tokens_details": {"cached_tokens": 0},
                "prompt_cache_hit_tokens": 4,
            },
            {"prompt_tokens": 10, "input_tokens": 9},
        ]:
            with self.subTest(raw=raw):
                result = audit_usage(raw, "chat")
                self.assertEqual(result.status, "invalid")
                self.assertIsNone(result.uncached)
                self.assertEqual(result.raw, raw)

    def test_incomplete_impossible_total(self):
        for raw, schema in [
            ({"prompt_tokens": 10, "total_tokens": 5}, "chat"),
            ({"completion_tokens": 10, "total_tokens": 5}, "chat"),
            ({"prompt_cache_hit_tokens": 6, "total_tokens": 5}, "chat"),
            (
                {"input_tokens": 5, "cache_read_input_tokens": 6, "total_tokens": 10},
                "anthropic",
            ),
        ]:
            with self.subTest(raw=raw):
                result = audit_usage(raw, schema)
                self.assertEqual(result.status, "invalid")
                self.assertIsNone(result.prompt)

    def test_negative_independent_buckets(self):
        for key in (
            "completion_tokens",
            "prompt_cache_hit_tokens",
            "cache_write_tokens",
            "total_tokens",
        ):
            self.assertEqual(audit_usage({key: -1}, "chat").status, "invalid")

    def test_partial_receipts_against_enumeration(self):
        # Exhaustive small-domain oracle: enumerate possible nonnegative
        # input/cache/output partitions and project them to each wire schema.
        for schema in ("chat", "anthropic"):
            keys = (
                (
                    "prompt_tokens",
                    "prompt_cache_hit_tokens",
                    "cache_write_tokens",
                    "completion_tokens",
                    "total_tokens",
                )
                if schema == "chat"
                else (
                    "input_tokens",
                    "cache_read_input_tokens",
                    "cache_creation_input_tokens",
                    "output_tokens",
                    "total_tokens",
                )
            )
            feasible = set()
            for u, r, w, o in itertools.product(range(9), repeat=4):
                if u + r + w + o > 8:
                    continue
                full = (u + r + w if schema == "chat" else u, r, w, o, u + r + w + o)
                for known in itertools.product((False, True), repeat=5):
                    feasible.add(
                        tuple(v if present else None for v, present in zip(full, known))
                    )
            for receipt in itertools.product((None, 0, 1, 2), repeat=5):
                raw = {k: v for k, v in zip(keys, receipt) if v is not None}
                result = audit_usage(raw, schema)
                self.assertEqual(
                    result.status != "invalid", receipt in feasible, (schema, raw)
                )

    def test_bad_values(self):
        for v in [True, -1, 1.5, "1", None, [], {}]:
            self.assertEqual(
                audit_usage({"prompt_tokens": v}, "chat").status, "invalid"
            )
        self.assertEqual(
            audit_usage({"prompt_tokens_details": 5}, "chat").status, "invalid"
        )
        self.assertEqual(audit_usage([], "chat").status, "invalid")
        self.assertEqual(audit_usage({}, "unknown").status, "invalid")

    def test_anthropic(self):
        result = audit_usage(
            {
                "input_tokens": 20,
                "output_tokens": 7,
                "cache_read_input_tokens": 80,
                "cache_creation_input_tokens": 10,
            },
            "anthropic",
        )
        self.assertEqual(
            (result.status, result.prompt, result.uncached, result.output),
            ("valid", 110, 20, 7),
        )
        partial = audit_usage({"input_tokens": 20, "output_tokens": 7}, "anthropic")
        self.assertEqual(
            (partial.status, partial.prompt, partial.uncached), ("partial", None, 20)
        )

    def test_same_alias(self):
        result = audit_usage(
            {
                "prompt_tokens": 10,
                "completion_tokens": 3,
                "prompt_tokens_details": {"cached_tokens": 4},
                "prompt_cache_hit_tokens": 4,
                "cache_write_tokens": 0,
            },
            "chat",
        )
        self.assertEqual((result.status, result.read), ("valid", 4))

    def test_chat_aliases_and_malformed_parent(self):
        raw = {
            "prompt_tokens": 10,
            "completion_tokens": 2,
            "cache_read_input_tokens": 4,
            "cache_creation_input_tokens": 1,
        }
        self.assertEqual(audit_usage(raw, "chat").uncached, 5)
        for parent in (None, [], 5):
            self.assertEqual(
                audit_usage({**raw, "prompt_tokens_details": parent}, "chat").status,
                "invalid",
            )

    def test_snapshot(self):
        raw = {"prompt_tokens_details": {"cached_tokens": 2}}
        result = audit_usage(raw, "chat")
        raw["prompt_tokens_details"]["cached_tokens"] = 1
        self.assertEqual(result.raw["prompt_tokens_details"]["cached_tokens"], 2)


if __name__ == "__main__":
    unittest.main()
