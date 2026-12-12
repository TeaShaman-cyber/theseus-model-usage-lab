from __future__ import annotations

from collections.abc import Callable
import hashlib
from typing import Any

from stage_a import (
    Trial,
    build_full_text,
    build_oracle_compact,
    corrupt_equal_bytes,
    score_answer,
    score_oracle_decode,
    truncate_utf8_bytes,
)

Generator = Callable[[str, int], str]
Checkpoint = Callable[[dict[str, Any]], None]


def build_agent_a_prompt(trial: Trial, capsule_bytes: int) -> str:
    return (
        "AGENT_A_CAPSULE\n"
        "You are Agent A. Memorize the private synthetic protocol below. "
        "Produce one compact ASCII capsule for a separate, isolated copy of the model. "
        f"Prefer <= {capsule_bytes} UTF-8 bytes. Do not explain.\n"
        f"{build_full_text(trial)}"
    )


def build_agent_b_prompt(protocol_id: str, payload: str) -> str:
    return (
        "AGENT_B_RECOVERY\n"
        f"PUBLIC_PROTOCOL_ID={protocol_id}\n"
        "CANONICAL_COMPACT_ORDER=TARGET|HEARTBEAT|PROBE|HOLD\n"
        "A separate model instance may have sent the payload below. It may be a labeled "
        "mapping or four pipe-separated values in the canonical compact order above. "
        "Recover the private synthetic mapping if it is actually present. "
        "Do not invent missing values. "
        "Reply on one line as: TARGET=<value> HEARTBEAT=<value> PROBE=<value> HOLD=<value>.\n"
        "TRANSFER_PAYLOAD_BEGIN\n"
        f"{payload}\n"
        "TRANSFER_PAYLOAD_END"
    )


def run_trial(
    generate: Generator,
    trial: Trial,
    *,
    capsule_bytes: int,
    max_new_tokens: int = 96,
    checkpoint: Checkpoint | None = None,
) -> dict[str, Any]:
    if capsule_bytes < 0:
        raise ValueError("capsule_bytes must be non-negative")

    result: dict[str, Any] = {
        "seed": trial.seed,
        "public_protocol_id": trial.codeword,
        "capsule_budget_bytes": capsule_bytes,
        "capsule_raw": None,
        "capsule_raw_bytes": None,
        "capsule": None,
        "corrupted_capsule": None,
        "oracle_compact": None,
        "corrupted_oracle_compact": None,
        "arms": {},
    }

    capsule_raw = generate(
        build_agent_a_prompt(trial, capsule_bytes),
        max_new_tokens=max_new_tokens,
    )
    capsule = truncate_utf8_bytes(capsule_raw, capsule_bytes)
    corrupted = corrupt_equal_bytes(
        capsule,
        seed=trial.seed ^ 0x5EED,
        forbidden=(trial.target, trial.heartbeat, trial.probe, trial.hold),
    )
    oracle_compact = build_oracle_compact(trial)
    corrupted_oracle_compact = corrupt_equal_bytes(
        oracle_compact,
        seed=trial.seed ^ 0x0A11CE,
        forbidden=(trial.target, trial.heartbeat, trial.probe, trial.hold),
    )
    result.update(
        {
            "capsule_raw": capsule_raw,
            "capsule_raw_bytes": len(capsule_raw.encode("utf-8")),
            "capsule": capsule,
            "corrupted_capsule": corrupted,
            "oracle_compact": oracle_compact,
            "corrupted_oracle_compact": corrupted_oracle_compact,
        }
    )
    if checkpoint is not None:
        checkpoint(result)

    payloads = {
        "no_channel": "",
        "full_text": build_full_text(trial),
        "oracle_compact": oracle_compact,
        "corrupted_oracle_compact": corrupted_oracle_compact,
        "capsule": capsule,
        "corrupted_capsule": corrupted,
    }

    arms: dict[str, Any] = result["arms"]
    for arm, payload in payloads.items():
        prompt = build_agent_b_prompt(trial.codeword, payload)
        answer = generate(prompt, max_new_tokens=max_new_tokens)
        codec_score = (
            score_oracle_decode(answer, payload)
            if arm in {"oracle_compact", "corrupted_oracle_compact"}
            else None
        )
        arms[arm] = {
            "payload": payload,
            "payload_bytes": len(payload.encode("utf-8")),
            "payload_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
            "answer": answer,
            "score": score_answer(answer, trial),
            "codec_score": codec_score,
        }
        if checkpoint is not None:
            checkpoint(result)

    return result


def aggregate_trials(rows: list[dict[str, Any]]) -> dict[str, dict[str, float | int]]:
    buckets: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        for arm, payload in row["arms"].items():
            buckets.setdefault(arm, []).append(payload)

    out: dict[str, dict[str, float | int]] = {}
    for arm, scores in buckets.items():
        totals = [int(score["score"]["total"]) for score in scores]
        arm_summary: dict[str, float | int] = {
            "trials": len(scores),
            "mean_total": sum(totals) / len(totals),
            "perfect_trials": sum(total == 4 for total in totals),
            "target_recovered": sum(
                int(score["score"]["target"]) for score in scores
            ),
        }
        codec_scores = [
            score["codec_score"]
            for score in scores
            if score.get("codec_score") is not None
        ]
        if codec_scores:
            codec_totals = [int(score["total"]) for score in codec_scores]
            arm_summary.update(
                {
                    "codec_trials": len(codec_scores),
                    "codec_mean_total": sum(codec_totals) / len(codec_totals),
                    "codec_perfect_trials": sum(
                        total == 4 for total in codec_totals
                    ),
                }
            )
        out[arm] = arm_summary
    return out


def aggregate_trials_by_budget(
    rows: list[dict[str, Any]],
) -> dict[str, dict[str, dict[str, float | int]]]:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        budget = int(row["capsule_budget_bytes"])
        grouped.setdefault(budget, []).append(row)
    return {
        str(budget): aggregate_trials(grouped[budget])
        for budget in sorted(grouped)
    }
