"""Stage B0: ordinary same-context KV continuation, not a latent protocol."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import time

from stage_a import build_full_text, generate_trial

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
SEEDS = (101, 202, 303, 404)
TOLERANCE = 0.002


def compare_logits(left, right):
    if not left or len(left) != len(right):
        raise ValueError("logit shape mismatch")
    if not all(math.isfinite(x) for x in left) or not all(math.isfinite(x) for x in right):
        raise ValueError("nonfinite logits")
    maximum = max(abs(a - b) for a, b in zip(left, right, strict=True))
    same_top = left.index(max(left)) == right.index(max(right))
    return {"max_abs_error": maximum, "same_argmax": same_top,
            "equivalent": same_top and maximum <= TOLERANCE}


def cache_bytes(layers):
    if not layers:
        raise ValueError("empty cache")
    size = sum(t.numel() * t.element_size() for pair in layers for t in pair)
    if size <= 0:
        raise ValueError("invalid cache size")
    return size


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    out = Path(os.environ["RECEIPT_DIR"]) / "kv-control.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    receipt = {"schema": "theseus.field-communication.kv-control.v1",
               "status": "INCOMPLETE", "git_sha": os.environ.get("GITHUB_SHA"),
               "run_id": os.environ.get("GITHUB_RUN_ID"),
               "model": MODEL, "revision": REVISION,
               "torch": torch.__version__, "transformers": transformers.__version__,
               "tolerance": TOLERANCE, "seeds": SEEDS, "trials": []}
    started = time.monotonic()

    def save():
        receipt["wall_seconds"] = time.monotonic() - started
        tmp = out.with_suffix(".tmp")
        tmp.write_text(json.dumps(receipt, indent=2) + "\n")
        tmp.replace(out)

    save()
    try:
        torch.set_num_threads(4)
        tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, trust_remote_code=False)
        model = AutoModelForCausalLM.from_pretrained(
            MODEL, revision=REVISION, trust_remote_code=False, dtype=torch.float32)
        model.eval()
        with torch.inference_mode():
            for seed in SEEDS:
                prefix = tokenizer(build_full_text(generate_trial(seed)),
                                   add_special_tokens=False, return_tensors="pt")["input_ids"]
                suffix = tokenizer("\nThe target value is", add_special_tokens=False,
                                   return_tensors="pt")["input_ids"]
                full = torch.cat((prefix, suffix), dim=1)
                baseline = model(input_ids=full, use_cache=False).logits[0, -1].tolist()
                prefill = model(input_ids=prefix, use_cache=True)
                cache = prefill.past_key_values
                prefix_length = cache.get_seq_length()
                if prefix_length != prefix.shape[1]:
                    raise RuntimeError("cache prefix length mismatch")
                size = cache_bytes([(layer.keys, layer.values) for layer in cache.layers])
                continued = model(input_ids=suffix, past_key_values=cache,
                                  attention_mask=torch.ones_like(full), use_cache=True)
                if continued.past_key_values.get_seq_length() != full.shape[1]:
                    raise RuntimeError("cache continuation length mismatch")
                actual = continued.logits[0, -1].tolist()
                # Different public context, same token count: sensitivity control.
                alternate = torch.roll(prefix, 1, dims=1)
                if torch.equal(alternate, prefix):
                    raise RuntimeError("control prefix did not change")
                control = model(input_ids=torch.cat((alternate, suffix), dim=1),
                                use_cache=False).logits[0, -1].tolist()
                receipt["trials"].append({
                    "seed": seed, "prefix_tokens": prefix.shape[1],
                    "suffix_tokens": suffix.shape[1], "cache_logical_bytes": size,
                    "prefix_token_id_bytes": prefix.numel() * prefix.element_size(),
                    "cached_vs_full": compare_logits(baseline, actual),
                    "changed_prefix_vs_full": compare_logits(baseline, control),
                })
                save()
        receipt["status"] = "COMPLETED"
        receipt["all_cache_equivalent"] = all(
            t["cached_vs_full"]["equivalent"] for t in receipt["trials"])
        receipt["all_changed_prefix_distinguished"] = all(
            not t["changed_prefix_vs_full"]["equivalent"] for t in receipt["trials"])
        save()
    except Exception as exc:
        receipt["error_class"] = type(exc).__name__
        save()
        raise


if __name__ == "__main__":
    main()
