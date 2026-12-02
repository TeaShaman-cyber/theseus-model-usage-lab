"""Finite benign CRUXEval-O subset; never execute dataset code or model output."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

from cpu_quality import QualityHandler, run_prompt
from cpu_schema_calibration import save
from qwen_coder_calibration import MODELS, payload

ROOT = Path(__file__).resolve().parents[1] / 'runs/20261202-cruxeval-cpu'
DATASET_SHA = '8368b81047dc5014e4caf5a2f97604eff7644e0ecd7415e3ceeb184bbc2e0c96'
MANIFEST_SHA = '868c2be040921a470b7fcf96f335839b3b879a3c3c02d361d5d980f126d1ed44'
ALLOWED = (ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.Assign,
           ast.AugAssign,ast.For,ast.If,ast.Expr,ast.Name,ast.Load,ast.Store,
           ast.Constant,ast.List,ast.Tuple,ast.Subscript,ast.Slice,ast.BinOp,
           ast.UnaryOp,ast.BoolOp,ast.Compare,ast.IfExp,ast.ListComp,
           ast.comprehension,ast.Call,ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,
           ast.Mod,ast.USub,ast.UAdd,ast.Not,ast.And,ast.Or,ast.Eq,ast.NotEq,
           ast.Lt,ast.LtE,ast.Gt,ast.GtE)
CALLS = {'len','sum','min','max','abs','sorted','range','enumerate','zip',
         'list','tuple','int','bool'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def literal(v):
    if type(v) in (int,bool):
        return abs(v)<=1000000
    return type(v) in (list,tuple) and len(v)<=20 and all(literal(x) for x in v)


def eligible(r):
    try:
        tree=ast.parse(r['code'])
        i=ast.literal_eval('('+r['input']+',)')
        o=ast.literal_eval(r['output'])
        return (literal(i) and literal(o) and len(tree.body)==1
                and isinstance(tree.body[0],ast.FunctionDef)
                and all(isinstance(n,ALLOWED)
                        and (not isinstance(n,ast.Call) or isinstance(n.func,ast.Name) and n.func.id in CALLS)
                        and (not isinstance(n,ast.Constant) or literal(n.value))
                        for n in ast.walk(tree)))
    except (ValueError,SyntaxError,TypeError,RecursionError):
        return False


def freeze(dataset):
    raw=dataset.read_bytes()
    if digest(raw)!=DATASET_SHA:
        raise ValueError('dataset identity mismatch')
    rows=[json.loads(line) for line in raw.splitlines()]
    if len(rows)!=800 or len({r['id'] for r in rows})!=800:
        raise ValueError('dataset cardinality mismatch')
    selected=sorted((r for r in rows if eligible(r)),
                    key=lambda r:digest(('theseus-cruxeval-o-v1:'+r['id']).encode()))
    if len(selected)!=17:
        raise ValueError('unexpected subset cardinality')
    cases=[{k:r[k] for k in ('id','code','input')} for r in selected]
    gold={r['id']:r['output'] for r in selected}
    for name,value in [('cases.json',cases),('gold.json',gold)]:
        with (ROOT/name).open('x') as out:
            json.dump(value,out,sort_keys=True,indent=2)
            out.write('\n')
    manifest={'dataset_revision':'b96af0450242eb4da433032b90998f25588a5d0f',
              'dataset_sha256':DATASET_SHA,'upstream_count':800,
              'ids':[r['id'] for r in cases],
              'files':{n:digest((ROOT/n).read_bytes()) for n in ('cases.json','gold.json')}}
    with (ROOT/'manifest.json').open('x') as out:
        json.dump(manifest,out,sort_keys=True,indent=2)
        out.write('\n')


def fixtures():
    raw=(ROOT/'manifest.json').read_bytes()
    if digest(raw)!=MANIFEST_SHA:
        raise ValueError('frozen manifest changed')
    m=json.loads(raw)
    for name in ('cases.json','gold.json'):
        if digest((ROOT/name).read_bytes())!=m['files'][name]:
            raise ValueError('frozen fixture changed')
    rows=json.loads((ROOT/'cases.json').read_bytes())
    gold=json.loads((ROOT/'gold.json').read_bytes())
    if [r['id'] for r in rows]!=m['ids'] or set(gold)!=set(m['ids']):
        raise ValueError('fixture identity mismatch')
    return rows,gold


def prompt(case):
    row=next((r for r in fixtures()[0] if r['id']==case),None)
    if row is None:
        raise ValueError('unknown frozen task')
    return ('Predict the exact Python return value of the function call below. '
            'Return only a Python literal, without explanation or Markdown fences.\n\n'
            +row['code']+'\n\nf('+row['input']+')')


def equal(a,b):
    if type(a) is not type(b):
        return False
    if isinstance(a,(list,tuple)):
        return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b


def score(raw,gold,complete):
    if not complete or not isinstance(raw,str) or len(raw)>4096:
        return {'valid':False,'correct':False}
    try:
        value=ast.literal_eval(raw.strip())
        if not literal(value):
            return {'valid':False,'correct':False}
    except (ValueError,SyntaxError,TypeError,RecursionError):
        return {'valid':False,'correct':False}
    return {'valid':True,'correct':equal(value,ast.literal_eval(gold))}


def plan(model):
    if model not in MODELS:
        raise ValueError('unsupported model')
    rows=[]
    for r in fixtures()[0]:
        t=prompt(r['id'])
        native=json.dumps({'messages':[{'role':'user','content':t}]}).encode()
        rows.append({'model':model,'id':r['id'],'profile':'author',
                     'prompt_sha256':digest(t.encode()),
                     'wire_sha256':digest(payload(native,model,'author'))})
    return rows


def measure(pin):
    class Handler(QualityHandler):
        def provider_payload(self,raw):
            return payload(raw,pin['model'],'author')
    return run_prompt(None,prompt(pin['id']),'direct',handler=Handler)


def verify(row,gold):
    pin,z=row['plan'],row['result']
    if z.get('prompt_sha256')!=pin['prompt_sha256']:
        raise ValueError('prompt mismatch')
    if z.get('request_sha256')!=pin['wire_sha256']:
        if not (z.get('request_sha256') is None and z.get('transport_complete') is False):
            raise ValueError('request mismatch')
    if row['score']!=score(z.get('raw',''),gold[pin['id']],z.get('transport_complete') is True):
        raise ValueError('score mismatch')


def execute(model,path):
    rows=plan(model)
    _,gold=fixtures()
    snapshot={'model':model,'status':'RUNNING','rows':[]}
    with path.open('x') as out:
        json.dump(snapshot,out)
    for pin in rows:
        try:
            result=measure(pin)
        except Exception as exc:
            result={'prompt_sha256':pin['prompt_sha256'],'raw':'','transport_complete':False,
                    'execution_error':type(exc).__name__}
        row={'plan':pin,'result':result,
             'score':score(result.get('raw',''),gold[pin['id']],result.get('transport_complete') is True)}
        verify(row,gold)
        snapshot['rows'].append(row)
        save(path,snapshot)
    snapshot['status']='COMPLETE'
    save(path,snapshot)
    return snapshot


def collect(records):
    _,gold=fixtures()
    models=[r['model'] for r in records]
    if len(set(models))!=len(models) or not set(models)<=set(MODELS):
        raise ValueError('unexpected or duplicate shard')
    found=dict(zip(models,records))
    rows,unresolved,summary=[],[],[]
    for model in MODELS:
        schedule=plan(model)
        record=found.get(model)
        prefix=record['rows'] if record else []
        if [r['plan'] for r in prefix]!=schedule[:len(prefix)]:
            raise ValueError('schedule mismatch')
        if record and (record['status'] not in ('RUNNING','COMPLETE') or
                       record['status']=='COMPLETE' and len(prefix)!=len(schedule)):
            raise ValueError('invalid shard state')
        for row in prefix:
            verify(row,gold)
        rows.extend(prefix)
        unresolved.extend(schedule[len(prefix):])
        summary.append({'model':model,'planned':len(schedule),'recorded':len(prefix),
                        'completed':sum(r['result'].get('transport_complete') is True for r in prefix),
                        'valid':sum(r['score']['valid'] for r in prefix),
                        'correct':sum(r['score']['correct'] for r in prefix)})
    complete=not unresolved and all(r['status']=='COMPLETE' for r in records)
    return {'status':'COMPLETE_SCHEDULE' if complete else 'PARTIAL_SCHEDULE',
            'planned':len(MODELS)*len(fixtures()[0]),'recorded':len(rows),
            'completed':sum(x['completed'] for x in summary),
            'summary':summary,'unresolved':unresolved,'rows':rows}


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='command',required=True)
    f=sub.add_parser('freeze')
    f.add_argument('dataset',type=Path)
    r=sub.add_parser('run')
    r.add_argument('model',choices=MODELS)
    r.add_argument('receipt',type=Path)
    a=sub.add_parser('combine')
    a.add_argument('directory',type=Path)
    a.add_argument('output',type=Path)
    args=cli.parse_args()
    if args.command=='freeze':
        freeze(args.dataset)
    elif args.command=='run':
        print(json.dumps({k:v for k,v in execute(args.model,args.receipt).items() if k!='rows'}))
    else:
        data=collect([json.loads(p.read_text()) for p in sorted(args.directory.rglob('crux-receipt.json'))])
        save(args.output,data)
        print(json.dumps({k:v for k,v in data.items() if k!='rows'},indent=2))
        if data['status']!='COMPLETE_SCHEDULE':
            raise SystemExit(2)
