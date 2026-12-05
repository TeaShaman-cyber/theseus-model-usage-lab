"""Read-only GitHub latency sample. No model requests or PR mutations."""
import concurrent.futures
import datetime as dt
import json
import math
import re
import statistics
import subprocess

REPOS = ["theseus-session-search-lab", "theseus-dreaming-worker",
         "theseus-repo-search-lab", "theseus-public-observatory",
         "theseus-needle-lab", "theseus-1f916-client"]
OWNER = "TeaShaman-cyber"
FIELDS = "number,createdAt,mergedAt,headRefOid,additions,deletions,changedFiles,commits,comments,reviews"


def time(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def bot(value):
    return value.get("author", {}).get("login", "").removesuffix("[bot]") == "chatgpt-codex-connector"


def fetch(repo):
    return repo, json.loads(subprocess.check_output(
        ["gh", "pr", "list", "-R", OWNER + "/" + repo, "--state", "merged",
         "--limit", "30", "--json", FIELDS], timeout=90))


def measure(repo, p):
    head = p["headRefOid"]
    record = {"repo": repo, "pr": p["number"], "head": head,
              "size": p["additions"] + p["deletions"], "files": p["changedFiles"],
              "created": p["createdAt"], "merged": p["mergedAt"]}
    bc = [x for x in p["comments"] if bot(x)]
    br = [x for x in p["reviews"] if bot(x)]
    record["visible_codex"] = bool(bc or br)
    manual = sorted(time(x["createdAt"]) for x in p["comments"]
                    if not bot(x) and re.fullmatch(r"\s*@codex\s+review\s*", x["body"], re.I))
    done = []
    for x in bc:
        m = re.search(r"\*\*Reviewed commit:\*\*\s*`([0-9a-f]{7,40})`", x["body"])
        if "<!-- codex-review-receipt:v1 -->" in x["body"] and m and head.startswith(m[1]):
            done.append((time(x["createdAt"]), "receipt"))
    for x in br:
        if x.get("commit", {}).get("oid") == head and x.get("submittedAt"):
            done.append((time(x["submittedAt"]), "review"))
    done = sorted(x for x in done if time(p["createdAt"]) <= x[0] <= time(p["mergedAt"]))
    record["final_head_result"] = bool(done)
    if not done:
        return record
    end, kind = done[0]
    record.update(result_at=end.isoformat(), result_kind=kind)
    commits = [time(x["committedDate"]) for x in p["commits"] if x["oid"] == head]
    if not commits:
        return record
    eligible = [t for t in manual if max(commits[0], time(p["createdAt"])) <= t <= end]
    if eligible:
        record.update(trigger_count=len(eligible), latest_trigger=eligible[-1].isoformat(),
                      first_trigger=eligible[0].isoformat(),
                      seconds=(end-eligible[-1]).total_seconds(),
                      first_trigger_seconds=(end-eligible[0]).total_seconds())
    return record


def stats(rows):
    values = sorted(r["seconds"] for r in rows if "seconds" in r)
    if not values:
        return None
    return dict(n=len(values), mean_seconds=statistics.mean(values),
                median_seconds=statistics.median(values),
                p90_seconds=values[math.ceil(.9*len(values))-1],
                max_seconds=values[-1], within_180=sum(v<=180 for v in values))


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        rows = [measure(repo, p) for repo, prs in pool.map(fetch, REPOS) for p in prs]
    single = [r for r in rows if r.get("trigger_count")==1]
    return {"schema":1,"observed_at":dt.datetime.now(dt.timezone.utc).isoformat(),
            "selection":"up to 30 most recent merged PRs per repository",
            "coverage":{repo:dict(merged=sum(r["repo"]==repo for r in rows),
                                  visible_codex=sum(r["repo"]==repo and r["visible_codex"] for r in rows),
                                  final_head_result=sum(r["repo"]==repo and r["final_head_result"] for r in rows),
                                  matched=sum(r["repo"]==repo and "seconds" in r for r in rows)) for repo in REPOS},
            "all_matched":stats(rows),"single_trigger":stats(single),
            "by_repo":{repo:stats([r for r in single if r["repo"]==repo]) for repo in REPOS},
            "size_bins":{label:stats([r for r in single if lo<=r["size"]<=hi])
                         for label,lo,hi in [("0-100",0,100),("101-300",101,300),("301-1000",301,1000),("1001+",1001,10**12)]},
            "rows":rows}


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
