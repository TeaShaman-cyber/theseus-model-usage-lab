"""Synthetic format-comprehension control; not a diagnosis benchmark."""
import json
from compact import serialize
LETTERS='XYZ'
def fixtures():
    rows=[]
    names=('cedar','linden','maple')
    for kind in range(4):
        for variant in range(3):
            target=(kind+variant)%3
            cards=[]
            for i,name in enumerate(names):
                metric=dict(file='trace_source',component=name,metric='RPC.mean_elapsed',score=3.0+i,baseline_n=30,window_n=5,median=10.0,mad=1.0,peak_time=1000+100*i,peak_value=90.0 if i==target else 20.0+i)
                db=dict(metric,file='jdbc_target',metric='JDBC.failure_fraction',peak_value=0.5 if i==target else 0.0)
                evidence={'T':[metric],'D':[db]} if not(kind==3 and i==target) else {'T':[metric]}
                cards.append(dict(component=name,ranks={k:i+1 for k in evidence},evidence=evidence))
            # Rotate option position independently from the position of the card.
            order=names[variant:]+names[:variant] if kind%2==0 else names[::-1]
            if kind==0:q='Which component has trace_source RPC.mean_elapsed peak_time '+str(1000+100*target)+'?'
            elif kind==1:q='Which component has the highest trace_source RPC.mean_elapsed peak_value?'
            elif kind==2:q='Which component has jdbc_target JDBC.failure_fraction peak_value 0.5?'
            else:q='Which component has no jdbc_target measurement at all (not a zero value)?'
            rows.append(dict(id=f'{kind}-{variant}',cards=cards,question=q,options=dict(zip(LETTERS,order)),gold=LETTERS[order.index(names[target])]))
    # Balance actual answer position by a deterministic rotation, not by changing evidence.
    for i,r in enumerate(rows):
        answer=r['options'][r['gold']]
        order=list(r['options'].values());order.remove(answer);order.insert(i%3,answer)
        r['options']=dict(zip(LETTERS,order));r['gold']=LETTERS[i%3]
    return rows
def prompt(row,compact):
    options='; '.join(f'{k}: {v}' for k,v in row['options'].items())
    return ('Read the evidence. In columnar JSON, column names define array positions. T is trace source, D is JDBC target. Missing observation is not zero. '
            'Answer exactly one letter X, Y, or Z, no explanation.\nQuestion: '+row['question']+'\nOptions: '+options+'\nEvidence:\n'+serialize(row['cards'],compact))
def score(raw,gold):
    text=raw.strip()
    return text in LETTERS and len(text)==1,text==gold
