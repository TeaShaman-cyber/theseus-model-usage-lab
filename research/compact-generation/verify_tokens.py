"""Independent token receipt check; requires pinned tokenizer files, not model weights."""
import hashlib,json,pathlib,sys
from jinja2 import Environment,StrictUndefined
from tokenizers import Tokenizer
from pilot import fixtures,prompt,score
PIN={'tokenizer.json':'c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539',
     'tokenizer_config.json':'5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583'}
def verify(receipt,root):
    assert receipt['source_sha']=='7929888e774bed057713a857ceb376cf1b7b3cb2'
    for file,sha in PIN.items():
        assert hashlib.sha256((root/file).read_bytes()).hexdigest()==sha==receipt['files'][file]
    tok=Tokenizer.from_file(str(root/'tokenizer.json'))
    cfg=json.loads((root/'tokenizer_config.json').read_text())
    template=Environment(undefined=StrictUndefined).from_string(cfg['chat_template'])
    expected=[]
    for i,c in enumerate(fixtures()):
        for compact in ([False,True] if i%2==0 else [True,False]):
            text=template.render(messages=[{'role':'user','content':prompt(c,compact)}],tools=None,add_generation_prompt=True)
            expected.append((c,'compact' if compact else 'verbose',tok.encode(text,add_special_tokens=False).ids))
    assert len(expected)==len(receipt['rows'])
    for (c,form,ids),r in zip(expected,receipt['rows']):
        assert r['id']==c['id'] and r['form']==form and r['input_ids']==ids
        assert r['input_tokens']==len(ids)
        assert r['output_tokens']==len(r['output_ids'])
        assert tok.decode(r['output_ids'],skip_special_tokens=True)==r['raw']
        assert score(r['raw'],c['gold'])==(r['valid'],r['correct'])
    print('24 exact prompt token sequences and output decodings verified')
if __name__=='__main__':verify(json.load(open(sys.argv[1])),pathlib.Path(sys.argv[2]))
