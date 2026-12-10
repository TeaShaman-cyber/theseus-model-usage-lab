"""Experimental projection for complete replacement events only."""
def latest(rows):
    by_key = {}
    previous = 0
    for row in rows:
        seq = row["seq"]
        if type(seq) is not int or seq <= previous:
            raise ValueError("event order must be strictly increasing")
        previous = seq
        by_key[row["key"]] = row
    return sorted(by_key.values(), key=lambda row: row["seq"])

def score(rows):
    selected = [r for r in latest(rows)
                if (r["state"], r["category"], r["depot"]) == ("open","tea","north")]
    return sum(r["units"] * r["price_cents"] for r in selected), [r["seq"] for r in selected]
