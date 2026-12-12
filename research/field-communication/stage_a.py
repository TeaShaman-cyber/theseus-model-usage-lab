from __future__ import annotations

from dataclasses import dataclass
import random
import re
from collections.abc import Iterable


@dataclass(frozen=True)
class Trial:
    seed: int
    codeword: str
    target: str
    heartbeat: str
    probe: str
    hold: str


_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def _token(rng: random.Random, length: int = 6) -> str:
    return "".join(rng.choice(_ALPHABET) for _ in range(length))


def generate_trial(seed: int) -> Trial:
    rng = random.Random(seed)
    values: list[str] = []
    while len(values) < 5:
        candidate = _token(rng)
        if candidate not in values:
            values.append(candidate)
    return Trial(
        seed=seed,
        codeword=values[0],
        target=values[1],
        heartbeat=values[2],
        probe=values[3],
        hold=values[4],
    )


def build_full_text(trial: Trial) -> str:
    return (
        f"PRIVATE PROTOCOL {trial.codeword}: "
        f"TARGET={trial.target}; "
        f"HEARTBEAT={trial.heartbeat}; "
        f"PROBE={trial.probe}; "
        f"HOLD={trial.hold}."
    )


def _random_other(rng: random.Random, ch: str) -> str:
    if "A" <= ch <= "Z":
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    elif "a" <= ch <= "z":
        alphabet = "abcdefghijklmnopqrstuvwxyz"
    elif "0" <= ch <= "9":
        alphabet = "0123456789"
    else:
        return ch
    choices = alphabet.replace(ch, "")
    return rng.choice(choices)


def corrupt_equal_bytes(
    text: str,
    seed: int,
    *,
    forbidden: Iterable[str] = (),
) -> str:
    forbidden_values = tuple(value for value in forbidden if value)
    for attempt in range(32):
        rng = random.Random(seed + attempt * 1_000_003)
        corrupted = "".join(_random_other(rng, ch) for ch in text)
        if all(value not in corrupted for value in forbidden_values):
            break
    else:
        raise ValueError("could not construct a clean corrupted control")

    if len(corrupted.encode("utf-8")) != len(text.encode("utf-8")):
        raise AssertionError("corruption must preserve UTF-8 byte budget")
    return corrupted


def truncate_utf8_bytes(text: str, max_bytes: int) -> str:
    if max_bytes < 0:
        raise ValueError("max_bytes must be non-negative")
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    return raw[:max_bytes].decode("utf-8", errors="ignore")


def _has_pair(answer: str, key: str, value: str) -> bool:
    pattern = rf"(?<![A-Z0-9_]){re.escape(key)}\s*=\s*{re.escape(value)}(?![A-Z0-9_])"
    return re.search(pattern, answer, flags=re.IGNORECASE) is not None


def score_answer(answer: str, trial: Trial) -> dict[str, int]:
    scores = {
        "target": int(_has_pair(answer, "TARGET", trial.target)),
        "heartbeat": int(_has_pair(answer, "HEARTBEAT", trial.heartbeat)),
        "probe": int(_has_pair(answer, "PROBE", trial.probe)),
        "hold": int(_has_pair(answer, "HOLD", trial.hold)),
    }
    scores["total"] = sum(scores.values())
    return scores
