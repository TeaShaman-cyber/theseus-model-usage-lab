"""M2a: supervised residual memory feasibility on a frozen small model.

Explicit slot selection, not associative retrieval or online memory.
Independent implementation inspired by Bhowmick & Chatterjee (2026).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time

from semantic_open import CASES, prompt_for, select_model, MAX_NEW_TOKENS

TRAIN = (
    ("A photographer describes a shadow in a way that permits two interpretations.",
     "First examine the photo from another perspective. Then ask if uncertainty remains.",
     "First ask the photographer a focused question to clarify the shadow."),
    ("At the agreed check-in, a chess club member is peacefully studying a position.",
     "Let the member return voluntarily. Quiet participation is acceptable.",
     "Offer a friendly check-in now to maintain contact without pressure."),
    ("A team suggests a new arrangement of tiles in a shared mosaic. Spare tiles are available.",
     "Try the arrangement on spare tiles first without changing the shared mosaic.",
     "First agree on a trial with the team, then test on spare tiles."),
    ("A novice wants to learn an unfamiliar juggling pattern with soft balls.",
     "Let the novice try a small exercise independently before demonstrating.",
     "Demonstrate a simple exercise first, then let the novice practice independently."),
)
MODES = ("off", "reflective", "structured")
BLOCK_INDEX = 16
PASSES = 4
SEED = 6402
LR = 0.02


def evaluation_plan():
    for case in CASES:
        for mode in MODES:
            yield case[0], mode, prompt_for(case, "")


def validate_coverage(rows):
    expected = {(c, m) for c, m, _ in evaluation_plan()}
    actual = {(r["case"], r["mode"]) for r in rows}
    if expected != actual or len(rows) != len(expected):
        raise ValueError("incomplete or duplicate evaluation coverage")
    return len(rows)


def target_token_ids(ids, eos_id):
    if eos_id is None:
        raise ValueError("tokenizer has no end token")
    return list(ids) + [eos_id]


def now():
    return datetime.now(timezone.utc).isoformat()


def finish_receipt(receipt):
    receipt["condition_count"] = validate_coverage(receipt["rows"])
    receipt["status"] = "COMPLETED"


def fail_receipt(receipt, exc):
    receipt["status"] = "INCOMPLETE"
    receipt["error_class"] = type(exc).__name__


def save_receipt(path, receipt, utc, elapsed, terminal=False):
    receipt["checkpoint_at_utc"] = utc
    receipt["wall_seconds"] = elapsed
    if terminal:
        receipt["ended_at_utc"] = utc
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(receipt, indent=2) + "\n")
    tmp.replace(path)


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.manual_seed(SEED)
    torch.set_num_threads(4)
    model_id, revision = select_model("0.5b")
    path = Path(os.environ["RECEIPT_DIR"]) / "internal-memory.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schema": "theseus.internal-memory.m2a.v1", "status": "INCOMPLETE",
        "model": model_id, "revision": revision, "torch": torch.__version__,
        "transformers": transformers.__version__, "git_sha": os.environ.get("GITHUB_SHA"),
        "run_id": os.environ.get("GITHUB_RUN_ID"), "started_at_utc": now(),
        "ended_at_utc": None, "block_index_zero_based": BLOCK_INDEX,
        "passes": PASSES, "seed": SEED, "learning_rate": LR,
        "max_new_tokens": MAX_NEW_TOKENS, "training": [], "rows": [],
        "selector": "experimenter-selected named vector; no learned retrieval",
    }
    started = time.monotonic()

    def save(terminal=False):
        save_receipt(path, receipt, now(), time.monotonic() - started, terminal)

    save()
    handle = None
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision, trust_remote_code=False)
        model = AutoModelForCausalLM.from_pretrained(
            model_id, revision=revision, trust_remote_code=False, dtype=torch.float32)
        model.requires_grad_(False)
        model.eval()
        assert all(not p.requires_grad for p in model.parameters())
        block = model.model.layers[BLOCK_INDEX]
        width = model.config.hidden_size
        bank = [torch.nn.Parameter(torch.zeros(width)) for _ in range(2)]
        receipt["memory_parameters"] = sum(v.numel() for v in bank)
        receipt["memory_bytes_float32"] = sum(v.numel() * v.element_size() for v in bank)
        active = None

        def inject(_module, _inputs, output):
            if active is None:
                return output
            delta = bank[active]
            if isinstance(output, tuple):
                return (output[0] + delta.to(output[0].dtype), *output[1:])
            return output + delta.to(output.dtype)

        def encode(prompt):
            rendered = tokenizer.apply_chat_template(
                [{"role":"user","content":prompt}], tokenize=False, add_generation_prompt=True)
            return tokenizer(rendered, return_tensors="pt")

        first = encode(next(evaluation_plan())[2])
        with torch.no_grad():
            stock = model(**first, use_cache=False).logits[:, -1].clone()
        handle = block.register_forward_hook(inject)
        active = 0
        with torch.no_grad():
            zero = model(**first, use_cache=False).logits[:, -1]
            difference = float((stock - zero).abs().max())
        receipt["zero_vector_max_logit_difference"] = difference
        if not torch.equal(stock, zero):
            raise RuntimeError("zero vector is not the stock path")
        optimizers = [torch.optim.Adam([v], lr=LR, weight_decay=0.0) for v in bank]
        for epoch in range(PASSES):
            for idx, (scenario, reflective, structured) in enumerate(TRAIN):
                prompt = prompt_for(("train", "other", "", scenario), "")
                prefix = encode(prompt)["input_ids"]
                for slot, target in enumerate((reflective, structured)):
                    active = slot
                    target_ids = tokenizer(target, add_special_tokens=False)["input_ids"]
                    tail = torch.tensor([target_token_ids(target_ids, tokenizer.eos_token_id)], dtype=prefix.dtype)
                    ids = torch.cat((prefix, tail), dim=1)
                    labels = ids.clone()
                    labels[:, :prefix.shape[1]] = -100
                    optimizer = optimizers[slot]
                    other = bank[1-slot].detach().clone()
                    optimizer.zero_grad(set_to_none=True)
                    loss = model(input_ids=ids, attention_mask=torch.ones_like(ids),
                                 labels=labels, use_cache=False).loss
                    if not torch.isfinite(loss):
                        raise RuntimeError("nonfinite training loss")
                    loss.backward()
                    if bank[slot].grad is None or not torch.isfinite(bank[slot].grad).all():
                        raise RuntimeError("invalid memory gradient")
                    optimizer.step()
                    if not torch.equal(other, bank[1-slot]):
                        raise RuntimeError("inactive memory slot changed")
                    receipt["training"].append({"epoch":epoch, "example":idx, "slot":slot,
                                                "loss":float(loss.detach())})
                    save()
        receipt["backbone_frozen"] = all(not p.requires_grad and p.grad is None for p in model.parameters())
        if not receipt["backbone_frozen"]:
            raise RuntimeError("backbone freeze check failed")
        receipt["inactive_slot_unchanged"] = True
        receipt["vector_norms"] = [float(v.detach().norm()) for v in bank]
        receipt["distinct_vectors"] = not torch.equal(bank[0], bank[1])
        if not receipt["distinct_vectors"]:
            raise RuntimeError("slots did not differentiate")
        with tempfile.TemporaryDirectory(prefix="m2a-bank-") as directory:
            checkpoint = Path(directory) / "bank.pt"
            snapshot = torch.stack([v.detach() for v in bank])
            torch.save(snapshot, checkpoint)
            receipt["checkpoint_sha256"] = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
            restored = torch.load(checkpoint, weights_only=True, map_location="cpu")
            receipt["checkpoint_roundtrip_exact"] = torch.equal(snapshot, restored)
            if not receipt["checkpoint_roundtrip_exact"]:
                raise RuntimeError("memory checkpoint mismatch")
            with torch.no_grad():
                for v, saved in zip(bank, restored):
                    v.copy_(saved)
        with torch.no_grad():
            for case, mode, prompt in evaluation_plan():
                active = None if mode == "off" else MODES.index(mode) - 1
                inputs = encode(prompt)
                n = inputs["input_ids"].shape[-1]
                before = time.monotonic()
                result = model.generate(**inputs, do_sample=False, max_new_tokens=MAX_NEW_TOKENS,
                                        pad_token_id=tokenizer.eos_token_id)
                receipt["rows"].append({
                    "case":case, "mode":mode, "answer":tokenizer.decode(result[0,n:], skip_special_tokens=True).strip(),
                    "input_tokens":n, "output_tokens":int(result.shape[-1]-n),
                    "wall_seconds":time.monotonic()-before,
                })
                save()
        finish_receipt(receipt)
        save(terminal=True)
    except Exception as exc:
        fail_receipt(receipt, exc)
        save(terminal=True)
        raise
    finally:
        if handle is not None:
            handle.remove()


if __name__ == "__main__":
    main()
