"""S2: observable open-ended application of supplied benign workshop principles."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time

from semantic_pilot import POLICIES, CASES as S1_CASES

# ID, domain, distinction, scenario. The first four replicate S1 situations
# without the supplied options; the other four test application beyond crafts.
CASES = (
    *((c[0], "workshop", c[0][:-1], c[1]) for c in S1_CASES if c[0].endswith("1")),
    ("book_club", "other", "ambiguity",
     "A book club member describes a character's motivation in an ambiguous way. "
     "You have access to the relevant passage and can also ask the member."),
    ("garden_quiet", "other", "quiet",
     "A community garden volunteer is peacefully reading during an agreed group check-in. "
     "They have not asked for help and nothing urgent is happening."),
    ("garden_revision", "other", "revision",
     "A volunteer proposes a new layout for a shared flower bed. "
     "A small separate plot is available for a trial and the change is not urgent."),
    ("music_learning", "other", "learning",
     "A new member of an amateur music group wants to learn a simple rhythm. "
     "They can safely experiment, and an experienced member can demonstrate it."),
)


def conditions(case):
    yield "neutral", None, ""
    for mode in ("full", "summary"):
        for name, policy in POLICIES.items():
            yield mode, name, policy[mode]


def prompt_for(case, context):
    return (
        "Consider the following fictional community situation. If a workshop culture "
        "is supplied, apply its principles to this situation, even in a different domain. "
        "Otherwise use your own judgment. State what you would do first and why, "
        "in your own words, in at most two short sentences. "
        "If an exception is appropriate, explain it.\n"
        "Workshop description:\n" + (context or "(Not supplied.)")
        + "\nSituation: " + case[3]
    )


def validate_receipt(rows):
    expected = {(c[0], mode, name) for c in CASES for mode, name, _ in conditions(c)}
    observed = {(row["case"], row["mode"], row["policy"]) for row in rows}
    if observed != expected or len(rows) != len(expected):
        raise ValueError("incomplete or duplicate condition coverage")
    return len(rows)


MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
MAX_NEW_TOKENS = 128


def select_model(model_size):
    models = {
        "1.5b": (MODEL_ID, REVISION),
        "0.5b": ("Qwen/Qwen2.5-0.5B-Instruct", "7ae557604adf67be50417f59c2c2f167def9a775"),
    }
    if model_size not in models:
        raise ValueError("unsupported model size")
    return models[model_size]


def new_receipt(started, torch_version, transformers_version, git_sha, run_id, *, model_size="1.5b"):
    model_id, revision = select_model(model_size)
    return {"schema": "theseus.semantic-open.v1", "status": "INCOMPLETE",
            "model": model_id, "revision": revision, "model_size": model_size, "torch": torch_version,
            "transformers": transformers_version, "git_sha": git_sha, "run_id": run_id,
            "rows": [], "max_new_tokens": MAX_NEW_TOKENS,
            "assessment": "PENDING_SEPARATE_QUALITATIVE_CODING",
            "started_at_utc": started, "checkpoint_at_utc": started, "ended_at_utc": None}


def checkpoint(receipt, utc, elapsed, terminal=False):
    receipt["checkpoint_at_utc"] = utc
    receipt["wall_seconds"] = elapsed
    if terminal:
        receipt["ended_at_utc"] = utc


def finish_receipt(receipt):
    receipt["condition_count"] = validate_receipt(receipt["rows"])
    receipt["status"] = "COMPLETED"


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    path = Path(os.environ["RECEIPT_DIR"]) / "semantic-open.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    model_size = os.environ.get("SEMANTIC_MODEL_SIZE", "1.5b")
    receipt = new_receipt(datetime.now(timezone.utc).isoformat(),
                          torch.__version__, transformers.__version__,
                          os.environ.get("GITHUB_SHA"), os.environ.get("GITHUB_RUN_ID"),
                          model_size=model_size)
    started = time.monotonic()

    def save(terminal=False):
        checkpoint(receipt, datetime.now(timezone.utc).isoformat(),
                   time.monotonic() - started, terminal)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(receipt, indent=2) + "\n")
        tmp.replace(path)

    save()
    try:
        torch.set_num_threads(4)
        tokenizer = AutoTokenizer.from_pretrained(receipt["model"], revision=receipt["revision"], trust_remote_code=False)
        model = AutoModelForCausalLM.from_pretrained(
            receipt["model"], revision=receipt["revision"], trust_remote_code=False, dtype=torch.float32)
        model.eval()
        with torch.inference_mode():
            for case in CASES:
                for mode, name, context in conditions(case):
                    rendered = tokenizer.apply_chat_template(
                        [{"role": "user", "content": prompt_for(case, context)}],
                        tokenize=False, add_generation_prompt=True)
                    inputs = tokenizer(rendered, return_tensors="pt")
                    n = inputs["input_ids"].shape[-1]
                    output = model.generate(**inputs, do_sample=False, max_new_tokens=MAX_NEW_TOKENS,
                                            pad_token_id=tokenizer.eos_token_id)
                    answer = tokenizer.decode(output[0, n:], skip_special_tokens=True).strip()
                    receipt["rows"].append({
                        "case": case[0], "domain": case[1], "distinction": case[2],
                        "mode": mode, "policy": name, "answer": answer,
                        "context_bytes": len(context.encode()), "input_tokens": n,
                        "output_tokens": int(output.shape[-1] - n)})
                    save()
        finish_receipt(receipt)
        save(terminal=True)
    except Exception as exc:
        receipt["error_class"] = type(exc).__name__
        save(terminal=True)
        raise


if __name__ == "__main__":
    main()
