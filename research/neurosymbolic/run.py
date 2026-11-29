"""Pinned CPU forward pass; identical model logits for baseline and hybrid."""
import hashlib
import json
import os
import pathlib
import resource
import shutil
import time
from importlib.metadata import version
from pilot import LABELS, allowed, fixtures, select

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def main(make_fixtures=fixtures, status="CONSTRAINED_DECISION_PILOT"):
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer, AutoModelForCausalLM
    out=pathlib.Path(os.environ["RECEIPT_DIR"])
    out.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    torch.set_num_threads(4)
    torch.manual_seed(7)
    snapshot=pathlib.Path(snapshot_download(MODEL,revision=REVISION,
        allow_patterns=["*.json","*.safetensors","*.txt","*.jinja"]))
    if snapshot.name != REVISION:
        raise ValueError("wrong model snapshot")
    hashes={p.name:digest(p) for p in sorted(snapshot.iterdir()) if p.is_file()}
    if "model.safetensors" not in hashes:
        raise ValueError("missing weight file")
    tokenizer=AutoTokenizer.from_pretrained(snapshot,local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(snapshot,local_files_only=True,
        trust_remote_code=False,use_safetensors=True,dtype=torch.float32).eval()
    rows=make_fixtures()
    fixture_bytes=json.dumps(rows,sort_keys=True,separators=(",",":")).encode()
    results=[]
    with torch.inference_mode():
        for row in rows:
            begin=time.monotonic()
            prompt=tokenizer.apply_chat_template([{"role":"user","content":row["prompt"]}],
                tokenize=False,add_generation_prompt=True)
            ids=tokenizer.encode(prompt,add_special_tokens=False)
            candidates=[]
            for letter in "XYZ":
                extended=tokenizer.encode(prompt+letter,add_special_tokens=False)
                if extended[:-1]!=ids or len(extended)!=len(ids)+1:
                    raise ValueError("choice is not a single continuation token")
                candidates.append(extended[-1])
            if len(set(candidates))!=3:
                raise ValueError("duplicate candidate tokens")
            tensor=torch.tensor([ids],dtype=torch.long)
            logits=model(input_ids=tensor).logits[0,-1,candidates].float().tolist()
            permitted=allowed(row["certified"])
            baseline=select(logits,row["order"],set(LABELS))
            hybrid=select(logits,row["order"],permitted)
            result=dict(id=row["id"],order=row["order"],gold=row["gold"],
                certified=row["certified"],allowed=sorted(permitted),logits=logits,
                baseline=baseline,hybrid=hybrid,
                symbolic=next(iter(permitted)) if len(permitted)==1 else None,
                prompt_tokens=len(ids),candidate_tokens=candidates,
                seconds=time.monotonic()-begin)
            if "case" in row:
                result["case"]=row["case"]
            results.append(result)
            print(json.dumps(result,allow_nan=False),flush=True)
    receipt=dict(status=status,model=MODEL,revision=REVISION,
        source_sha=os.environ["GITHUB_SHA"],files=hashes,fixture_sha256=hashlib.sha256(fixture_bytes).hexdigest(),
        versions={name:version(name) for name in ("torch","transformers","huggingface-hub")},
        dtype="float32",device="cpu",seed=7,rows=results,
        seconds=time.monotonic()-started,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        free_after=shutil.disk_usage(os.environ["RUNNER_TEMP"]).free)
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n")
    print("RECEIPT_WRITTEN",flush=True)

if __name__=="__main__":
    main()
