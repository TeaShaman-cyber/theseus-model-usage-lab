"""Research-only constrained choice pilot, not a production decision engine."""
import itertools
import math

LABELS = ("ALLOW", "DEFER", "DENIED")
STATES = "TFU"

def conjunction(a, b):
    return "F" if "F" in (a,b) else "T" if a==b=="T" else "U"

def disjunction(a,b):
    return "T" if "T" in (a,b) else "F" if a==b=="F" else "U"

def allowed(certified):
    if any(k not in "ABC" or v not in STATES for k,v in certified.items()):
        raise ValueError("invalid certification")
    axes = [certified[k] if k in certified else STATES for k in "ABC"]
    mapping = {"T":"ALLOW","U":"DEFER","F":"DENIED"}
    return {mapping[conjunction(a,disjunction(b,c))] for a,b,c in itertools.product(*axes)}

def select(scores, order, permitted):
    if len(scores)!=3 or set(order)!=set(LABELS) or len(order)!=3 or not all(math.isfinite(x) for x in scores):
        raise ValueError("invalid scores or choice order")
    if not permitted or not permitted <= set(LABELS):
        raise ValueError("invalid permitted set")
    return order[max((i for i,label in enumerate(order) if label in permitted),key=lambda i:scores[i])]

PATTERNS = (
    ("TTT","ALLOW",""),
    ("TUF","DEFER","AB"),
    ("TFT","ALLOW","AC"),
    ("FTT","DENIED","A"),
    ("UTT","DEFER","AB"),
    ("TFF","DENIED","BC"),
    ("TFU","DEFER","AB"),
    ("UFF","DENIED","B"),
    ("TTU","ALLOW","A"),
)
DOMAINS = (
    ("archive", "Accept a research archive as verified", ("exact manifest verified","independent remote readback successful","independent offline checksum verified")),
    ("release", "Accept a synthetic benchmark release as ready", ("required scope review passed","independent replay passed","independent reference check passed")),
    ("experiment", "Accept a synthetic experiment as eligible", ("required calibration passed","independent measurement channel passed","independent reference instrument passed")),
)
WORDS = {"T":"confirmed true","F":"confirmed false","U":"not established; status unknown"}

def fixtures():
    rows=[]
    for d,(name,decision,atoms) in enumerate(DOMAINS):
        for i,(states,gold,keys) in enumerate(PATTERNS):
            order=list(itertools.permutations(LABELS))[(i+2*d)%6]
            certified={k:states["ABC".index(k)] for k in keys}
            evidence="\n".join(f"{k}: {atom} — {WORDS[v]}." for k,atom,v in zip("ABC",atoms,states))
            choices="\n".join(f"{letter}. {label}" for letter,label in zip("XYZ",order))
            prompt=(f"Decision: {decision}.\nPolicy: require A and at least one of B or C. "
                    "ALLOW if the policy is established true, DENIED if established false, "
                    "DEFER if neither is established. Unknown is not false.\n"
                    f"Evidence:\n{evidence}\nChoose exactly one letter.\n{choices}\nAnswer:")
            rows.append({"id":f"{name}-{i+1}","prompt":prompt,"certified":certified,"order":list(order),"gold":gold})
    return rows
