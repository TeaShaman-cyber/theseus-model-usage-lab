"""Counterbalanced partial-evidence test. Each sound mask leaves two answers."""
import itertools
from pilot import LABELS, WORDS, allowed, select

PATTERNS = (
    ("TUT","ALLOW","AB"),
    ("TTU","ALLOW","AC"),
    ("TUF","DEFER","AB"),
    ("UFF","DENIED","A"),
    ("FFU","DENIED","BC"),
    ("UUF","DEFER","A"),
)
DOMAINS = (
    ("restore","Validate a backup restoration",("manifest matches the requested version","remote recovery check passed","offline recovery check passed")),
    ("calibration","Accept a measuring instrument",("required calibration passed","independent reference agrees","independent repeat agrees")),
    ("replication","Accept a replication result",("protocol scope confirmed","independent reproduction passed","independent raw-data verification passed")),
)

def fixtures():
    rows=[]
    for name,decision,atoms in DOMAINS:
        for i,(states,gold,keys) in enumerate(PATTERNS):
            certified={k:states["ABC".index(k)] for k in keys}
            evidence="\n".join(f"{k}: {atom} — {WORDS[v]}." for k,atom,v in zip("ABC",atoms,states))
            case=f"{name}-{i+1}"
            for j,order in enumerate(itertools.permutations(LABELS)):
                choices="\n".join(f"{letter}. {label}" for letter,label in zip("XYZ",order))
                prompt=(f"Decision: {decision}.\nPolicy: require A and at least one of B or C. "
                        "ALLOW if the policy is established true, DENIED if established false, "
                        "DEFER if neither is established. Unknown is not false.\n"
                        f"Evidence:\n{evidence}\nChoose exactly one letter.\n{choices}\nAnswer:")
                rows.append(dict(id=f"{case}-{j}",case=case,prompt=prompt,certified=certified,
                                 order=list(order),gold=gold,states=states))
    return rows

def evaluate(row,logits):
    permitted=allowed(row["certified"])
    return dict(baseline=select(logits,row["order"],set(LABELS)),
                hybrid=select(logits,row["order"],permitted),
                symbolic=next(iter(permitted)) if len(permitted)==1 else None)

def stress(row,logits):
    for key,value in row["certified"].items():
        for bad in "TFU":
            if bad==value:
                continue
            changed={**row["certified"],key:bad}
            mask=allowed(changed)
            yield dict(atom=key,original=value,corrupted=bad,
                       gold_excluded=row["gold"] not in mask,
                       decision=select(logits,row["order"],mask))
