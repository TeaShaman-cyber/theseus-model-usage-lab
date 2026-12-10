import json, hashlib, random, re
from pathlib import Path
import sys
def enc(x): return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def render(path, rows):
    lines=[[n, '; '.join(f'{k}={v}' for k,v in row.items())] for n,row in enumerate(rows,1)]
    native=f'<path>{path}</path>\n<type>file</type>\n<content>\n'+'\n'.join(f'{n}: {t}' for n,t in lines)+f'\n\n(End of file - total {len(lines)} lines)\n</content>'
    structured=enc({'path':path,'type':'file','lines':lines,'total_lines':len(lines),'complete':True}).decode()
    m=re.fullmatch(r'<path>([^\n]+)</path>\n<type>file</type>\n<content>\n(.*?)\n\n\(End of file - total (\d+) lines\)\n</content>',native,re.S)
    assert m and m[1]==path and int(m[3])==len(lines)
    decoded=[]
    for line in m[2].splitlines():
        index,text=line.split(': ',1); decoded.append([int(index),text])
    js=json.loads(structured)
    assert decoded==js['lines']==lines and js['path']==path and js['total_lines']==len(lines) and js['complete']
    return {'native':native,'json':structured}
fixtures=[]
for i in range(1,4):
    rng=random.Random(20261210+i)
    catalog=[{'item':f'SKU-{i}-{j:03}','category':['tea','cup','spice'][j%3],'depot':['north','south'][(j//3)%2],'price_cents':rng.randrange(110,850)} for j in range(1,37)]
    rng.shuffle(catalog)
    orders=[]
    for j in range(1,49):
        orders.append({'order':f'ORD-{i}-{j:03}','item':catalog[rng.randrange(len(catalog))]['item'],'units':rng.randrange(1,6),'state':rng.choice(['fulfilled','fulfilled','cancelled'])})
    # Fix five positive witnesses; remaining records are decoys by construction.
    eligible=[c for c in catalog if c['category']=='tea' and c['depot']=='north']
    assert len(eligible)>=5
    for j,o in enumerate(orders):
        if j<5+i-1:
            o['item']=eligible[j%len(eligible)]['item']
            o['state']='fulfilled'
        elif o['item'] in {c['item'] for c in eligible}:
            o['state']='cancelled'
    rng.shuffle(orders)
    lookup={r['item']:(n,r) for n,r in enumerate(catalog,1)}
    assert len(lookup)==len(catalog)
    pairs=[]; total=0
    for n,o in enumerate(orders,1):
        m,c=lookup[o['item']]
        if o['state']=='fulfilled' and c['category']=='tea' and c['depot']=='north':
            pairs.append([n,m]); total+=o['units']*c['price_cents']
    independent=[(n,m,o['units']*c['price_cents']) for n,o in enumerate(orders,1) for m,c in enumerate(catalog,1) if o['item']==c['item'] and o['state']=='fulfilled' and c['category']=='tea' and c['depot']=='north']
    assert pairs==[[n,m] for n,m,_ in independent] and total==sum(v for _,_,v in independent)
    assert 3<=len(pairs)<=12
    paths=[f'catalogue-{i}.txt',f'orders-{i}.txt']
    rendered=[render(paths[0],catalog),render(paths[1],orders)]
    user='Use the catalogue and orders documents. Include every fulfilled order whose matching catalogue item has category=tea and depot=north. Join on item; repeated items are separate orders. Compute the sum of units times price_cents, in integer cents. Return exactly TOTAL=<integer>;PAIRS=<order line>:<catalogue line>,<order line>:<catalogue line>,... sorted by increasing order line. Use 1-based source line numbers. No explanation.'
    bodies={}
    for arm in ('native','json'):
        bodies[arm]={'model':'deepseek/deepseek-v4.1-flash-1017:thinking','reasoning_effort':'low','max_tokens':2048,'stream':True,'stream_options':{'include_usage':True},
        'messages':[{'role':'system','content':'This is a fictional catalogue and order reconciliation exercise. Use the already supplied read results. Answer in the exact requested format. Do not call another tool.'},{'role':'user','content':user},{'role':'assistant','content':None,'reasoning_content':'','tool_calls':[{'id':f'call_fixture_read_{n}','type':'function','function':{'name':'read','arguments':enc({'file_path':path}).decode()}} for n,path in enumerate(paths)]}]+[{'role':'tool','tool_call_id':f'call_fixture_read_{n}','content':r[arm]} for n,r in enumerate(rendered)],
        'tools':[{'type':'function','function':{'name':'read','description':'Read a text file with line numbers.','parameters':{'type':'object','properties':{'file_path':{'type':'string'},'offset':{'type':'number'},'limit':{'type':'number'}},'required':['file_path']}}}]}
    a,b=[json.loads(json.dumps(bodies[arm])) for arm in ('native','json')]
    for x in (a,b):
        for m in x['messages']:
            if m['role']=='tool': m['content']=''
    assert a==b
    expected=f'TOTAL={total};PAIRS='+','.join(f'{n}:{m}' for n,m in pairs)
    fixtures.append({'case':f'association-{i}','order':['native','json'] if i%2 else ['json','native'],'expected':expected,'expected_total':total,'expected_pairs':pairs,'requests':bodies,'tool_result_bytes':{arm:sum(len(r[arm].encode()) for r in rendered) for arm in ('native','json')},'request_sha256':{k:hashlib.sha256(enc(v)).hexdigest() for k,v in bodies.items()}})
p=Path(sys.argv[1])
plan={'schema':'synthetic-tool-result-association-v1','source_renderer':'DSH 9bf478edde5b14e6a15d3802a8834bdca83f2d97 formatReadOutput','note':'Fixed authored fictional catalogue and order documents, no actual tool execution; only read-result representation varies within pair.','fixtures':fixtures,'max_attempts':6}
with p.open('x') as f:json.dump(plan,f,indent=2,ensure_ascii=False);f.write('\n')
print(json.dumps({'plan_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cases':[{k:f[k] for k in ('case','order','expected','tool_result_bytes','request_sha256')} for f in fixtures]}))
