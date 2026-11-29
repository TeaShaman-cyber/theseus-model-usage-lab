"""Read back a receipt and recompute all decisions from saved scores."""
import hashlib
import json
import sys
from pilot import fixtures, allowed, select, LABELS

def verify(receipt):
    rows=fixtures()
    digest=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    assert receipt["fixture_sha256"]==digest
    assert len(receipt["rows"])==len(rows)
    base=hybrid=wins=losses=resolved=symbolic_correct=unchanged=0
    for row,observed in zip(rows,receipt["rows"]):
        for k in ("id","order","gold","certified"):
            assert row[k]==observed[k],k
        permit=allowed(row["certified"])
        assert sorted(permit)==observed["allowed"]
        b=select(observed["logits"],row["order"],set(LABELS))
        h=select(observed["logits"],row["order"],permit)
        assert b==observed["baseline"] and h==observed["hybrid"]
        s=next(iter(permit)) if len(permit)==1 else None
        assert s==observed["symbolic"]
        base+=b==row["gold"]
        hybrid+=h==row["gold"]
        wins+=h==row["gold"] and b!=row["gold"]
        losses+=b==row["gold"] and h!=row["gold"]
        resolved+=s is not None
        symbolic_correct+=s==row["gold"]
        unchanged+=b==h
    return dict(total=len(rows),baseline_correct=base,hybrid_correct=hybrid,
        wins=wins,losses=losses,symbolic_resolved=resolved,
        symbolic_correct=symbolic_correct,unchanged=unchanged)

if __name__=="__main__":
    with open(sys.argv[1]) as f:
        print(json.dumps(verify(json.load(f)),indent=2))
