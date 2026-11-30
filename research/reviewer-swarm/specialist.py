"""Run the pinned task-specific encoder-decoder checkpoints on CPU."""
import json
import os
import sys
from pathlib import Path
from reviewer.pilot import materialized_snapshot, source_sha

ROOT = Path(__file__).resolve().parent


def prepare(key):
    from huggingface_hub import snapshot_download
    spec = json.loads((ROOT/'specialists.json').read_text())[key]
    path = Path.home()/'.cache/theseus-reviewer/specialist'/spec['revision']
    return materialized_snapshot(path, lambda: snapshot_download(
        spec['repo'], revision=spec['revision'], allow_patterns=list(spec['files'])), spec['files'])


def review_input(diff):
    tags = {'+':'<add>', '-':'<del>', ' ':'<keep>'}
    return ''.join(tags[line[0]]+line[1:] for line in diff.splitlines()
                   if line and line[0] in tags and not line.startswith(('+++','---')))


def run(key):
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    path = prepare(key)
    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True, trust_remote_code=False)
    model = AutoModelForSeq2SeqLM.from_pretrained(path, local_files_only=True,
        trust_remote_code=False, weights_only=True, use_safetensors=key=='edge-tests').eval()
    taskset = json.loads((ROOT/'tasks.json').read_text())
    role = 'review-diff' if key=='codereviewer' else 'edge-test'
    code = taskset['tasks'][role]['code']
    chunks = code.split('\n@@ ')[1:] if key=='codereviewer' else code.split('\n\ndef evaluate')
    if key=='edge-tests' and len(chunks)==2:
        chunks[1] = 'def evaluate'+chunks[1]
    outputs = []
    for chunk in chunks:
        prompt = review_input(chunk) if key=='codereviewer' else chunk
        ids = tokenizer(prompt, return_tensors='pt')
        if ids['input_ids'].shape[-1]>1024:
            raise ValueError('specialist input exceeds 1024 tokens')
        with torch.inference_mode():
            tokens = model.generate(**ids, do_sample=False, num_beams=1, max_new_tokens=192)[0]
        outputs.append({'input':prompt,'output':tokenizer.decode(tokens,skip_special_tokens=True),
                        'input_tokens':ids['input_ids'].shape[-1], 'output_tokens':len(tokens),
                        'finish':'stop' if tokens[-1].item()==tokenizer.eos_token_id else 'length'})
    if not outputs:
        raise ValueError('no inputs')
    row = {'worker':key+'-'+role,'model':key,'role':role,'target':taskset['target'],
           'target_head':taskset['head'],'source_sha':source_sha(), 'finish':'stop' if all(x['finish']=='stop' for x in outputs) else 'length',
           'output':'\n'.join(x['output'] for x in outputs),'raw':outputs}
    root = Path(os.environ['RUNNER_TEMP'])/'reviewer-matrix/receipt'
    root.mkdir(parents=True,exist_ok=True)
    (root/'result.json').write_text(json.dumps(row,indent=2))


if __name__=='__main__':
    if sys.argv[1]=='prepare':
        prepare(sys.argv[2])
    elif sys.argv[1]=='run':
        run(sys.argv[2])
    else:
        raise SystemExit('expected prepare or run')
