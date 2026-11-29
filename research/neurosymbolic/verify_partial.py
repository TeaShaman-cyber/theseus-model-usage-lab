"""Independent outcome oracle and receipt replay for the counterbalanced pilot."""
import collections
import hashlib
import itertools
import json
import math
import sys
from partial import fixtures, stress
from pilot import LABELS

def oracle(a,b,c):
    if a=="F" or b==c=="F":
        return "DENIED"
    if a=="T" and "T" in (b,c):
        return "ALLOW"
    return "DEFER"

def verify(receipt):
    rows=fixtures()
    assert receipt["status"]=="PARTIAL_EVIDENCE_PILOT"
    assert receipt["fixture_sha256"]==hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    assert len(receipt["rows"])==len(rows)==108
    totals=collections.Counter()
    groups=collections.defaultdict(collections.Counter)
    pairs=collections.defaultdict(collections.Counter)
    for row,obs in zip(rows,receipt["rows"]):
        for k in ("id","case","gold","order","certified"):
            assert row[k]==obs[k],k
        assert oracle(*row["states"])==row["gold"]
        assert all(row["states"]["ABC".index(k)]==v for k,v in row["certified"].items())
        mask={oracle(*vals) for vals in itertools.product("TFU",repeat=3)
              if all(vals["ABC".index(k)]==v for k,v in row["certified"].items())}
        assert len(mask)==2 and row["gold"] in mask and sorted(mask)==obs["allowed"]
        assert len(obs["logits"])==3 and all(math.isfinite(x) for x in obs["logits"])
        assert len(set(obs["candidate_tokens"]))==3
        ranked=sorted(zip(obs["order"],obs["logits"]),key=lambda p:-p[1])
        base=ranked[0][0]
        hybrid=next(label for label,_ in ranked if label in mask)
        assert obs["baseline"]==base and obs["hybrid"]==hybrid and obs["symbolic"] is None
        g=row["gold"]
        counts=dict(n=1,base=int(base==g),hybrid=int(hybrid==g),
                    wins=int(base!=g and hybrid==g),losses=int(base==g and hybrid!=g),
                    fixed=int(next(x for x in LABELS if x in mask)==g),
                    first=int(next(x for x in row["order"] if x in mask)==g),
                    excluded_top=int(base not in mask))
        totals.update(counts)
        groups[row["case"]].update(counts)
        pairs["/".join(sorted(mask))].update(counts)
        for v in stress(row,obs["logits"]):
            totals["stress_n"]+=1
            totals["stress_gold_excluded"]+=v["gold_excluded"]
            totals["stress_correct"]+=v["decision"]==g
            totals["stress_regressions"]+=hybrid==g and v["decision"]!=g
    return dict(totals,random_expected_correct=len(rows)/2,
                symbolic_resolved=0,cases=dict(groups),pairs=dict(pairs))

if __name__=="__main__":
    with open(sys.argv[1]) as f:
        print(json.dumps(verify(json.load(f)),indent=2,sort_keys=True))
