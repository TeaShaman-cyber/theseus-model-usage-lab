"""Read out a published J-lens on one CPU layer; no fitting or causal claim."""
import hashlib
import json
import os
import pathlib
import resource
import shutil
import time
from importlib.metadata import version

from receipt import validate

MODEL = 'openai-community/gpt2'
MODEL_REVISION = '607a30d783dfa663caf39e06633721c8d4cfcd7e'
LENS_REPO = 'neuronpedia/jacobian-lens'
LENS_REVISION = '0731326edff4ae730ffc5356fe1a4728c748b3a6'
LENS_FILE = 'gpt2-small/jlens/Salesforce-wikitext/gpt2_jacobian_lens.pt'
LENS_SHA = 'd1800a1335ada089ef2e1ec0e4bd4d5bd61e6011eacc31f8618fdb3d10aae762'
PROMPTS = ('The Eiffel Tower is in the city of', 'The largest planet in the Solar System is', 'A triangle has three sides and a square has', 'After the storm cleared, the night sky was')


def main():
    import torch
    from huggingface_hub import hf_hub_download
    from transformer_lens.model_bridge import TransformerBridge
    from transformer_lens.tools.analysis import JacobianLens

    torch.set_num_threads(4)
    torch.manual_seed(7)
    started = time.monotonic()
    free_before = shutil.disk_usage(os.environ['RUNNER_TEMP']).free
    path = pathlib.Path(hf_hub_download(LENS_REPO, LENS_FILE, revision=LENS_REVISION))
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != LENS_SHA:
            raise ValueError('lens digest mismatch')
    model = TransformerBridge.boot_transformers(MODEL, revision=MODEL_REVISION, device='cpu', dtype=torch.float32)
    model.eval()
    observed = model.original_model.config._commit_hash
    if observed != MODEL_REVISION:
        raise ValueError(f'model revision mismatch: {observed}')
    lens = JacobianLens.from_pretrained(str(path), model=model)
    print('MODEL_AND_LENS_LOADED', flush=True)
    results = []
    hook = 'blocks.6.hook_out'
    with torch.no_grad():
        for prompt in PROMPTS:
            t = time.monotonic()
            _, cache = model.run_with_cache(model.to_tokens(prompt), names_filter=[hook])
            h = cache[hook][0, -1].detach().float()
            a = lens.decompose(model, h, layer=6, k=8)
            b = lens.decompose(model, h, layer=6, k=8)
            error = float((h-a.j_space_component-a.non_j_space_component).norm()/h.norm())
            repeat = bool(torch.equal(a.support,b.support) and torch.equal(a.selected_support,b.selected_support) and torch.allclose(a.coordinates,b.coordinates,rtol=1e-5,atol=1e-6))
            row = {'prompt':prompt,'support':a.support.tolist(),'selected':a.selected_support.tolist(),'coordinates':a.coordinates.tolist(),'projection_error':error,'repeat_equal':repeat,'relative_error':float((h-a.reconstruction).norm()/h.norm()),'seconds':time.monotonic()-t}
            results.append(row)
            print(json.dumps(row,allow_nan=False),flush=True)
    receipt = {'status':'DECOMPOSITION_SMOKE_ONLY','model':MODEL,'model_revision':observed,'lens_revision':LENS_REVISION,'lens_sha256':LENS_SHA,'transformerlens_revision':'402647fd4d12cf6e3cc94c785e59f427f7491225','versions':{n:version(n) for n in ('torch','transformers','transformer-lens')},'source_sha':os.environ['GITHUB_SHA'],'layer':6,'k':8,'dtype':'float32','device':'cpu','seed':7,'prompts':results,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'seconds':time.monotonic()-started,'free_before':free_before,'free_after':shutil.disk_usage(os.environ['RUNNER_TEMP']).free}
    validate(receipt)
    pathlib.Path(os.environ['RECEIPT_DIR'],'receipt.json').write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n')
    print('DECOMPOSITION_SMOKE_PASS',flush=True)


if __name__ == '__main__':
    main()
