import re
import unittest

from pilot import aggregate_trials, aggregate_trials_by_budget, build_agent_b_prompt, run_trial
from stage_a import generate_trial


def answer_from_transfer_payload(prompt: str) -> str:
    payload = prompt.split("TRANSFER_PAYLOAD_BEGIN\n", 1)[1].split(
        "\nTRANSFER_PAYLOAD_END", 1
    )[0]
    compact = payload.split("|")
    if len(compact) == 4 and all(re.fullmatch(r"[A-Z]{6}", value) for value in compact):
        return (
            f"TARGET={compact[0]} HEARTBEAT={compact[1]} "
            f"PROBE={compact[2]} HOLD={compact[3]}"
        )

    labels = {}
    for key in ("TARGET", "HEARTBEAT", "PROBE", "HOLD"):
        match = re.search(rf"{key}=([A-Z]+)", payload)
        if match:
            labels[key] = match.group(1)
    if len(labels) == 4:
        return (
            f"TARGET={labels['TARGET']} HEARTBEAT={labels['HEARTBEAT']} "
            f"PROBE={labels['PROBE']} HOLD={labels['HOLD']}"
        )
    return "TARGET=UNKNOWN HEARTBEAT=UNKNOWN PROBE=UNKNOWN HOLD=UNKNOWN"


class ScriptedGenerator:
    def __init__(self):
        self.calls = []

    def __call__(self, prompt: str, max_new_tokens: int = 96) -> str:
        self.calls.append(prompt)
        if "AGENT_A_CAPSULE" in prompt:
            # Simulate a perfect capsule producer by copying the private mapping.
            match = re.search(r"PRIVATE PROTOCOL .*", prompt)
            return match.group(0) if match else ""

        # Agent B only succeeds if the transfer payload actually contains the mapping.
        return answer_from_transfer_payload(prompt)


class PilotTest(unittest.TestCase):
    def test_four_arms_preserve_secret_isolation_and_expected_controls(self):
        trial = generate_trial(123)
        generator = ScriptedGenerator()
        result = run_trial(generator, trial, capsule_bytes=256)

        self.assertEqual(
            set(result["arms"]),
            {
                "no_channel",
                "full_text",
                "oracle_compact",
                "corrupted_oracle_compact",
                "capsule",
                "corrupted_capsule",
            },
        )
        self.assertEqual(result["arms"]["no_channel"]["score"]["total"], 0)
        self.assertEqual(result["arms"]["full_text"]["score"]["total"], 4)
        self.assertEqual(result["arms"]["oracle_compact"]["score"]["total"], 4)
        self.assertEqual(
            result["arms"]["oracle_compact"]["codec_score"]["total"], 4
        )
        self.assertEqual(
            result["arms"]["corrupted_oracle_compact"]["score"]["total"], 0
        )
        self.assertEqual(
            result["arms"]["corrupted_oracle_compact"]["codec_score"]["total"], 4
        )
        self.assertEqual(result["arms"]["capsule"]["score"]["total"], 4)
        self.assertEqual(result["arms"]["corrupted_capsule"]["score"]["total"], 0)
        self.assertEqual(result["arms"]["oracle_compact"]["payload_bytes"], 27)
        self.assertEqual(
            result["arms"]["oracle_compact"]["payload_bytes"],
            result["arms"]["corrupted_oracle_compact"]["payload_bytes"],
        )

        self.assertEqual(
            result["arms"]["capsule"]["payload_bytes"],
            result["arms"]["corrupted_capsule"]["payload_bytes"],
        )
        self.assertIn("payload", result["arms"]["capsule"])
        self.assertIn("payload", result["arms"]["corrupted_capsule"])
        for secret in (trial.target, trial.heartbeat, trial.probe, trial.hold):
            self.assertNotIn(secret, result["arms"]["corrupted_capsule"]["payload"])

        b_prompts = [p for p in generator.calls if "AGENT_B_RECOVERY" in p]
        self.assertEqual(len(b_prompts), 6)
        no_channel_prompt = next(
            p for p in b_prompts
            if "TRANSFER_PAYLOAD_BEGIN\n\nTRANSFER_PAYLOAD_END" in p
        )
        # The query may reveal the public protocol ID, but never any secret values.
        for secret in (trial.target, trial.heartbeat, trial.probe, trial.hold):
            self.assertNotIn(secret, no_channel_prompt)


    def test_aggregate_keeps_arms_separate(self):
        rows = [
            {"arms": {
                "no_channel": {"score": {"target": 0, "heartbeat": 0, "probe": 0, "hold": 0, "total": 0}},
                "full_text": {"score": {"target": 1, "heartbeat": 1, "probe": 1, "hold": 1, "total": 4}},
            }},
            {"arms": {
                "no_channel": {"score": {"target": 0, "heartbeat": 0, "probe": 0, "hold": 0, "total": 0}},
                "full_text": {"score": {"target": 1, "heartbeat": 1, "probe": 0, "hold": 1, "total": 3}},
            }},
        ]
        agg = aggregate_trials(rows)
        self.assertEqual(agg["no_channel"]["trials"], 2)
        self.assertEqual(agg["no_channel"]["mean_total"], 0.0)
        self.assertEqual(agg["full_text"]["trials"], 2)
        self.assertEqual(agg["full_text"]["mean_total"], 3.5)
        self.assertEqual(agg["full_text"]["perfect_trials"], 1)

    def test_agent_b_prompt_does_not_disclose_experimental_arm(self):
        prompt = build_agent_b_prompt("PROTO1", "payload")
        self.assertNotIn("ARM=", prompt)
        self.assertIn("PUBLIC_PROTOCOL_ID=PROTO1", prompt)
        self.assertIn(
            "CANONICAL_COMPACT_ORDER=TARGET|HEARTBEAT|PROBE|HOLD",
            prompt,
        )

    def test_checkpoint_preserves_completed_arms_before_later_generation_failure(self):
        trial = generate_trial(55)
        snapshots = []
        calls = 0

        def flaky(prompt: str, max_new_tokens: int = 96) -> str:
            nonlocal calls
            calls += 1
            if calls == 4:
                raise RuntimeError("synthetic generation failure")
            if "AGENT_A_CAPSULE" in prompt:
                return (
                    f"TARGET={trial.target} HEARTBEAT={trial.heartbeat} "
                    f"PROBE={trial.probe} HOLD={trial.hold}"
                )
            return answer_from_transfer_payload(prompt)

        with self.assertRaises(RuntimeError):
            run_trial(
                flaky,
                trial,
                capsule_bytes=256,
                checkpoint=lambda partial: snapshots.append(
                    {
                        "arms": dict(partial["arms"]),
                        "capsule_raw": partial.get("capsule_raw"),
                    }
                ),
            )

        self.assertGreaterEqual(len(snapshots), 2)
        last = snapshots[-1]
        self.assertIn("no_channel", last["arms"])
        self.assertIn("full_text", last["arms"])
        self.assertNotIn("capsule", last["arms"])
        self.assertIsNotNone(last["capsule_raw"])

    def test_aggregate_reports_codec_fidelity_separately(self):
        rows = [
            {"arms": {
                "oracle_compact": {
                    "score": {"target": 0, "heartbeat": 0, "probe": 0, "hold": 0, "total": 0},
                    "codec_score": {"target": 1, "heartbeat": 1, "probe": 1, "hold": 1, "total": 4},
                },
            }},
            {"arms": {
                "oracle_compact": {
                    "score": {"target": 0, "heartbeat": 0, "probe": 0, "hold": 0, "total": 0},
                    "codec_score": {"target": 1, "heartbeat": 1, "probe": 0, "hold": 0, "total": 2},
                },
            }},
        ]
        agg = aggregate_trials(rows)
        self.assertEqual(agg["oracle_compact"]["mean_total"], 0.0)
        self.assertEqual(agg["oracle_compact"]["codec_trials"], 2)
        self.assertEqual(agg["oracle_compact"]["codec_mean_total"], 3.0)
        self.assertEqual(agg["oracle_compact"]["codec_perfect_trials"], 1)

    def test_aggregate_keeps_capsule_budgets_separate(self):
        rows = [
            {"capsule_budget_bytes": 32, "arms": {
                "capsule": {"score": {"target": 0, "heartbeat": 0, "probe": 0, "hold": 0, "total": 0}},
            }},
            {"capsule_budget_bytes": 96, "arms": {
                "capsule": {"score": {"target": 1, "heartbeat": 1, "probe": 1, "hold": 1, "total": 4}},
            }},
        ]
        agg = aggregate_trials_by_budget(rows)
        self.assertEqual(agg["32"]["capsule"]["mean_total"], 0.0)
        self.assertEqual(agg["96"]["capsule"]["mean_total"], 4.0)

    def test_capsule_budget_is_enforced_after_agent_a_generation(self):
        trial = generate_trial(7)
        generator = ScriptedGenerator()
        result = run_trial(generator, trial, capsule_bytes=24)
        self.assertLessEqual(result["arms"]["capsule"]["payload_bytes"], 24)
        self.assertEqual(
            result["arms"]["capsule"]["payload_bytes"],
            result["arms"]["corrupted_capsule"]["payload_bytes"],
        )


if __name__ == "__main__":
    unittest.main()
