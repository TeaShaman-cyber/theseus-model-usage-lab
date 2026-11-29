import hashlib,json,os,pathlib,resource,time
from importlib.metadata import version
from pilot import fixtures,prompt,score
MODEL='Qwen/Qwen2.5-0.5B-Instruct'
REV='7ae557604adf67be50417f59c2c2f167def9a775'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer,AutoModelForCausalLM
    start=time.monotonic()
    torch.set_num_threads(4);torch.manual_seed(7)
    snap=pathlib.Path(snapshot_download(MODEL,revision=REV,allow_patterns=['*.json','*.safetensors','*.txt','*.jinja']))
    assert snap.name==REV
    hashes={p.name:digest(p) for p in snap.iterdir() if p.is_file()}
    assert hashes['model.safetensors']=='fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe'
    tok=AutoTokenizer.from_pretrained(snap,local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(snap,local_files_only=True,trust_remote_code=False,use_safetensors=True,dtype=torch.float32).eval()
    rows=fixtures();results=[]
    with torch.inference_mode():
        for i,row in enumerate(rows):
            for form in ([False,True] if i%2==0 else [True,False]):
                text=tok.apply_chat_template([{'role':'user','content':prompt(row,form)}],tokenize=False,add_generation_prompt=True)
                ids=tok.encode(text,add_special_tokens=False)
                tensor=torch.tensor([ids],dtype=torch.long)
                begin=time.monotonic()
                out=model.generate(input_ids=tensor,attention_mask=torch.ones_like(tensor),do_sample=False,max_new_tokens=12,pad_token_id=tok.eos_token_id)
                new=out[0,len(ids):].tolist()
                raw=tok.decode(new,skip_special_tokens=True)
                valid,correct=score(raw,row['gold'])
                result=dict(id=row['id'],form='compact' if form else 'verbose',gold=row['gold'],input_ids=ids,output_ids=new,raw=raw,valid=valid,correct=correct,input_tokens=len(ids),output_tokens=len(new),seconds=time.monotonic()-begin)
                results.append(result);print({k:v for k,v in result.items() if k not in ('input_ids','output_ids')},flush=True)
    receipt=dict(model=MODEL,revision=REV,source_sha=os.environ['GITHUB_SHA'],files=hashes,versions={x:version(x) for x in ('torch','transformers','huggingface-hub')},dtype='float32',device='cpu',max_new_tokens=12,fixture_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest(),rows=results,seconds=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    pathlib.Path(os.environ['RECEIPT_DIR'],'receipt.json').write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
