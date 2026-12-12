import re
import unittest

from pilot import aggregate_trials, aggregate_trials_by_budget, run_trial
from stage_a import generate_trial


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
        payload = prompt.split("TRANSFER_PAYLOAD_BEGIN\n", 1)[1].split(
            "\nTRANSFER_PAYLOAD_END", 1
        )[0]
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


class PilotTest(unittest.TestCase):
    def test_four_arms_preserve_secret_isolation_and_expected_controls(self):
        trial = generate_trial(123)
        generator = ScriptedGenerator()
        result = run_trial(generator, trial, capsule_bytes=256)

        self.assertEqual(
            set(result["arms"]),
            {"no_channel", "full_text", "capsule", "corrupted_capsule"},
        )
        self.assertEqual(result["arms"]["no_channel"]["score"]["total"], 0)
        self.assertEqual(result["arms"]["full_text"]["score"]["total"], 4)
        self.assertEqual(result["arms"]["capsule"]["score"]["total"], 4)
        self.assertEqual(result["arms"]["corrupted_capsule"]["score"]["total"], 0)

        self.assertEqual(
            result["arms"]["capsule"]["payload_bytes"],
            result["arms"]["corrupted_capsule"]["payload_bytes"],
        )
        self.assertIn("payload", result["arms"]["capsule"])
        self.assertIn("payload", result["arms"]["corrupted_capsule"])
        for secret in (trial.target, trial.heartbeat, trial.probe, trial.hold):
            self.assertNotIn(secret, result["arms"]["corrupted_capsule"]["payload"])

        b_prompts = [p for p in generator.calls if "AGENT_B_RECOVERY" in p]
        self.assertEqual(len(b_prompts), 4)
        no_channel_prompt = next(
            p for p in b_prompts if "ARM=no_channel" in p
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
