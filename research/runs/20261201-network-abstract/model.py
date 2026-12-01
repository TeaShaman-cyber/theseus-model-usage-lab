"""Independent event-clock oracle and DuckDB finite schedule projection."""
import itertools
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parent


def classify(policy, header, gap, steps, terminal):
    idle=45 if policy=='current' else 300
    if header>idle:
        return 'HEADER_TIMEOUT'
    elapsed=0
    for i in range(steps):
        if gap>idle:
            return 'IDLE_TIMEOUT'
        elapsed+=gap
        last=i==steps-1
        if elapsed>600 and not (policy=='current' and last and terminal in ('eof','reset')):
            return 'TOTAL_TIMEOUT'
    if terminal=='done':
        return 'COMPLETE'
    if terminal=='eof':
        return 'INCOMPLETE'
    return 'ERROR'


def oracle_rows():
    rows=[]
    for p,h,g,n,e in itertools.product(('current','candidate'),(1,44,46,299,301),(1,44,46,200,299,301),(1,2,4,20),('done','eof','malformed','reset')):
        rows.append(dict(policy=p,header_s=h,gap_s=g,steps=n,terminal=e,outcome=classify(p,h,g,n,e)))
    return sorted(rows,key=lambda x:tuple(x.values()))


def sql_rows():
    output=subprocess.check_output(['/usr/local/bin/duckdb','-json','-c',(ROOT/'model.sql').read_text()],text=True)
    return json.loads(output)


if __name__=='__main__':
    rows=sql_rows()
    if rows!=oracle_rows():
        raise SystemExit('oracle mismatch')
    print(json.dumps(rows,sort_keys=True,indent=2))
