from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import sys
import time
from typing import Any

from pilot import aggregate_trials, aggregate_trials_by_budget, run_trial
from stage_a import generate_trial


STAGE_A_SCHEMA = "theseus.field-communication.stage-a.v3"
STAGE_A_ARMS = (
    "no_channel",
    "full_text",
    "oracle_compact",
    "corrupted_oracle_compact",
    "capsule",
    "corrupted_capsule",
)


STAGE_A_METRICS = {
    "original_recovery": (
        "score: exact recovery of the original private trial mapping"
    ),
    "codec_fidelity": (
        "codec_score: for positional oracle arms only, exact decoding of the values "
        "actually present in the transported payload, regardless of original truth"
    ),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
    parser.add_argument("--revision", default=None)
    parser.add_argument("--seeds", default="101,202")
    parser.add_argument("--capsule-bytes", default="32,96")
    parser.add_argument("--max-new-tokens", type=int, default=64)
    return parser.parse_args()


def csv_ints(value: str) -> list[int]:
    out = [int(item.strip()) for item in value.split(",") if item.strip()]
    if not out:
        raise ValueError("at least one integer is required")
    return out


def receipt_output_path() -> Path:
    return Path("research/field-communication/.stage-a.json")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def main() -> int:
    args = parse_args()

    import torch
    import transformers
    from huggingface_hub import HfApi, __version__ as hub_version
    from transformers import AutoModelForCausalLM, AutoTokenizer

    seeds = csv_ints(args.seeds)
    budgets = csv_ints(args.capsule_bytes)
    if any(value < 0 for value in budgets):
        raise ValueError("capsule byte budgets must be non-negative")

    info = HfApi().model_info(args.model, revision=args.revision)
    resolved_revision = info.sha
    if not resolved_revision:
        raise RuntimeError("Hugging Face did not return an immutable model revision")

    torch.set_num_threads(max(1, int(os.environ.get("OMP_NUM_THREADS", "4"))))
    tokenizer = AutoTokenizer.from_pretrained(
        args.model, revision=resolved_revision, trust_remote_code=False
    )
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        revision=resolved_revision,
        trust_remote_code=False,
        dtype=torch.float32,
    )
    model.eval()

    calls: list[dict[str, int | float]] = []
    rows: list[dict[str, Any]] = []
    current_trial: dict[str, Any] | None = None
    started_utc = utc_now_iso()
    started_monotonic = time.monotonic()
    output_path = receipt_output_path()

    def generate(prompt: str, max_new_tokens: int = 64) -> str:
        started = time.monotonic()
        rendered = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = tokenizer(rendered, return_tensors="pt")
        input_tokens = int(inputs["input_ids"].shape[-1])
        with torch.inference_mode():
            output = model.generate(
                **inputs,
                do_sample=False,
                max_new_tokens=max_new_tokens,
                pad_token_id=tokenizer.eos_token_id,
            )
        new_tokens = output[0, input_tokens:]
        answer = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        calls.append(
            {
                "input_tokens": input_tokens,
                "output_tokens": int(new_tokens.shape[-1]),
                "prompt_bytes": len(prompt.encode("utf-8")),
                "answer_bytes": len(answer.encode("utf-8")),
                "wall_seconds": round(time.monotonic() - started, 6),
            }
        )
        return answer

    def build_receipt(
        *,
        status: str,
        current: dict[str, Any] | None,
        ended_at_utc: str | None = None,
        failure: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return {
            "schema": STAGE_A_SCHEMA,
            "status": status,
            "source": {
                "git_sha": os.environ.get("GITHUB_SHA"),
                "github_run_id": os.environ.get("GITHUB_RUN_ID"),
                "github_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            },
            "coverage": {
                "observation_started_at_utc": started_utc,
                "last_checkpoint_at_utc": utc_now_iso(),
                "observation_ended_at_utc": ended_at_utc,
            },
            "model": {
                "id": args.model,
                "requested_revision": args.revision,
                "resolved_revision": resolved_revision,
                "provider_route": "huggingface_hub -> local transformers CPU",
                "frozen_weights": True,
                "conversation_state_shared": False,
                "cross_call_kv_shared": False,
            },
            "runtime": {
                "python": sys.version.split()[0],
                "platform": platform.platform(),
                "torch": torch.__version__,
                "transformers": transformers.__version__,
                "huggingface_hub": hub_version,
                "omp_num_threads": torch.get_num_threads(),
            },
            "protocol": {
                "seeds": seeds,
                "capsule_byte_budgets": budgets,
                "max_new_tokens": args.max_new_tokens,
                "arms": list(STAGE_A_ARMS),
                "metrics": STAGE_A_METRICS,
            },
            "aggregate": aggregate_trials(rows),
            "aggregate_by_budget": aggregate_trials_by_budget(rows),
            "completed_trials": rows,
            "current_trial": current,
            "generation_calls": calls,
            "failure": failure,
            "wall_seconds": round(time.monotonic() - started_monotonic, 6),
        }

    def write_checkpoint(
        *,
        status: str,
        current: dict[str, Any] | None,
        ended_at_utc: str | None = None,
        failure: dict[str, str] | None = None,
    ) -> None:
        receipt = build_receipt(
            status=status,
            current=current,
            ended_at_utc=ended_at_utc,
            failure=failure,
        )
        tmp = output_path.with_suffix(output_path.suffix + ".tmp")
        tmp.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
        tmp.replace(output_path)

    write_checkpoint(status="INCOMPLETE", current=None)

    try:
        for budget in budgets:
            for seed in seeds:
                current_trial = {
                    "seed": seed,
                    "capsule_budget_bytes": budget,
                    "phase": "agent_a",
                    "arms": {},
                }
                write_checkpoint(status="INCOMPLETE", current=current_trial)

                def checkpoint(partial: dict[str, Any]) -> None:
                    nonlocal current_trial
                    current_trial = copy.deepcopy(partial)
                    write_checkpoint(status="INCOMPLETE", current=current_trial)

                row = run_trial(
                    generate,
                    generate_trial(seed),
                    capsule_bytes=budget,
                    max_new_tokens=args.max_new_tokens,
                    checkpoint=checkpoint,
                )
                rows.append(row)
                current_trial = None
                write_checkpoint(status="INCOMPLETE", current=None)
    except Exception as exc:
        ended_at = utc_now_iso()
        write_checkpoint(
            status="INCOMPLETE",
            current=current_trial,
            ended_at_utc=ended_at,
            failure={
                "error_class": type(exc).__name__,
                "message": str(exc)[:500],
            },
        )
        raise

    ended_at = utc_now_iso()
    write_checkpoint(status="COMPLETED", current=None, ended_at_utc=ended_at)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
