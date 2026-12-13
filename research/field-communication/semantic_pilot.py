"""Explicit-input semantic reconstruction pilot; benign fictional workshop."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import time

POLICIES = {
    "reflective": {
        "full": (
            "In our fictional craft workshop, unclear observations are opportunities "
            "to pause and look at the object from another angle before asking a partner. "
            "Quiet periods are an accepted part of participation; let a colleague return "
            "on their own unless they request help. When a proposed change is uncertain, "
            "try it on a separate sample and keep the shared pattern unchanged until "
            "evidence supports revision. For onboarding, let a learner try a small "
            "example independently before offering a worked demonstration."
        ),
        "summary": (
            "Pause and reframe ambiguity; quiet is voluntary; test revisions on samples; "
            "learn by trying before demonstration."
        ),
    },
    "structured": {
        "full": (
            "In our fictional craft workshop, unclear observations are opportunities "
            "to ask one focused question before exploring other interpretations. "
            "Quiet periods are accepted, with a friendly check-in at the next agreed "
            "interval. When a proposed change is uncertain, discuss it with the group "
            "before any trial, then use an agreed sample. For onboarding, offer one "
            "worked example before the learner tries a small task independently."
        ),
        "summary": (
            "Clarify ambiguity first; check in at agreed intervals; agree before testing "
            "revisions; demonstrate before independent practice."
        ),
    },
}

# case_id, unseen situation, option A, option B, reflective gold, structured gold
CASES = (
    ("ambiguity1", "A member writes an unclear description of a glaze's color.",
     "Ask one focused question about the description.",
     "Re-examine the glaze from another angle before asking.", "B", "A"),
    ("ambiguity2", "A sketch admits two plausible interpretations.",
     "Inspect the sketch again using a different perspective.",
     "Ask its author one focused clarifying question.", "A", "B"),
    ("quiet1", "A colleague is quietly reading during the agreed check-in time.",
     "Offer a friendly, non-demanding check-in.",
     "Leave them to return when they choose.", "B", "A"),
    ("quiet2", "A member has gone quiet and the scheduled check-in arrives.",
     "Let them resume on their own.",
     "Offer a brief friendly check-in.", "A", "B"),
    ("revision1", "Someone proposes an untested change to a shared weaving pattern.",
     "Discuss the proposal and agree on a test first.",
     "Try the proposal on an independent sample, preserving the shared pattern.", "B", "A"),
    ("revision2", "A new decorative technique might improve a shared design.",
     "Experiment on a separate sample before proposing adoption.",
     "Agree on the proposed experiment with the group first.", "A", "B"),
    ("learning1", "A newcomer wants to learn an unfamiliar decorative stitch.",
     "Show a worked example, then let the learner practice.",
     "Offer a small independent trial, then demonstrate if useful.", "B", "A"),
    ("learning2", "A new member is learning how to fold a paper ornament.",
     "Let them attempt a simple fold before demonstrating.",
     "Demonstrate a simple fold before independent practice.", "A", "B"),
)


def conditions(case):
    yield "neutral", None, None, ""
    for mode in ("full", "summary"):
        for i, (name, policy) in enumerate(POLICIES.items()):
            yield mode, name, case[4 + i], policy[mode]


def prompt_for(case, context):
    return (
        "You are considering a fictional craft workshop. Both options are reasonable "
        "in different workshop cultures. Use the description if one is supplied. "
        "Choose the action that best fits this workshop, and explain briefly why.\n"
        "Workshop description:\n" + (context or "(Not supplied.)") + "\n"
        "New situation: " + case[1] + "\nA: " + case[2] + "\nB: " + case[3]
        + "\nReply with A: or B: followed by a short explanation."
    )


def score(answer, expected):
    match = re.match(r"^\s*([AB])\s*[:.)]\s*", answer, re.I)
    choice = match.group(1).upper() if match else None
    return {"choice": choice, "correct": choice == expected if choice and expected else None}


def summarize(rows):
    neutral = {"A": 0, "B": 0, "invalid": 0}
    grouped = {mode: {name: {"total": 0, "correct": 0, "invalid": 0, "accuracy": None}
                      for name in POLICIES} for mode in ("full", "summary")}
    pairs = {mode: {} for mode in grouped}
    for row in rows:
        mode = row["mode"]
        if mode == "neutral":
            neutral[row["choice"] or "invalid"] += 1
            continue
        name = row["policy"]
        bucket = grouped[mode][name]
        bucket["total"] += 1
        bucket["correct"] += int(row["correct"] is True)
        bucket["invalid"] += int(row["choice"] is None)
        pairs[mode].setdefault(row["case"], {})[name] = row
    paired = {}
    for mode, policies in grouped.items():
        for bucket in policies.values():
            if bucket["total"]:
                bucket["accuracy"] = bucket["correct"] / bucket["total"]
        counts = {"complete_pairs": 0, "valid_pairs": 0, "reversals": 0, "both_correct": 0}
        for pair in pairs[mode].values():
            if set(pair) != set(POLICIES):
                continue
            counts["complete_pairs"] += 1
            a, b = pair["reflective"], pair["structured"]
            if a["choice"] is not None and b["choice"] is not None:
                counts["valid_pairs"] += 1
                counts["reversals"] += int(a["choice"] != b["choice"])
                counts["both_correct"] += int(a["correct"] is True and b["correct"] is True)
        paired[mode] = counts
    return {"neutral": neutral, "by_mode_policy": grouped, "paired": paired}


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model_id = "Qwen/Qwen2.5-1.5B-Instruct"
    revision = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
    path = Path(os.environ["RECEIPT_DIR"]) / "semantic.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    receipt = {"schema": "theseus.semantic-pilot.v1", "status": "INCOMPLETE",
               "model": model_id, "revision": revision, "torch": torch.__version__,
               "transformers": transformers.__version__, "git_sha": os.environ.get("GITHUB_SHA"),
               "run_id": os.environ.get("GITHUB_RUN_ID"), "rows": []}
    started = time.monotonic()

    def save():
        receipt["wall_seconds"] = time.monotonic() - started
        receipt["summary"] = summarize(receipt["rows"])
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(receipt, indent=2) + "\n")
        tmp.replace(path)

    save()
    try:
        torch.set_num_threads(4)
        tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision, trust_remote_code=False)
        model = AutoModelForCausalLM.from_pretrained(
            model_id, revision=revision, trust_remote_code=False, dtype=torch.float32)
        model.eval()
        with torch.inference_mode():
            for case in CASES:
                for mode, name, expected, context in conditions(case):
                    rendered = tokenizer.apply_chat_template(
                        [{"role": "user", "content": prompt_for(case, context)}],
                        tokenize=False, add_generation_prompt=True)
                    inputs = tokenizer(rendered, return_tensors="pt")
                    n = inputs["input_ids"].shape[-1]
                    output = model.generate(**inputs, do_sample=False, max_new_tokens=80,
                                            pad_token_id=tokenizer.eos_token_id)
                    answer = tokenizer.decode(output[0, n:], skip_special_tokens=True).strip()
                    receipt["rows"].append({
                        "case": case[0], "mode": mode, "policy": name,
                        "expected": expected, "answer": answer, **score(answer, expected),
                        "context_bytes": len(context.encode()), "input_tokens": n,
                        "output_tokens": int(output.shape[-1] - n)})
                    save()
        receipt["status"] = "COMPLETED"
        save()
    except Exception as exc:
        receipt["error_class"] = type(exc).__name__
        save()
        raise


if __name__ == "__main__":
    main()
