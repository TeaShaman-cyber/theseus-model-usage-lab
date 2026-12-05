#!/bin/bash
# Replay exact producer workflow step on the pinned public historical Git trees.
# Disposable local clone, no new repository, credentials or standing runtime.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo="${1:-$HOME/work/theseus-session-search-lab}"
python="${PYTHON311:-$HOME/.local/bin/python3.11}"
tmp=$(mktemp -d /tmp/theseus-map-replay.XXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
uv venv --quiet --python "$python" "$tmp/venv"
uv pip install --quiet --no-cache --python "$tmp/venv/bin/python" -r "$here/requirements.txt"
test "$("$tmp/venv/bin/dekko" --version)" = "dekko 1.9.0"
for case in a b; do
    rev=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["source_revision"])' "$here/evidence-$case.json")
    git clone --quiet --shared --no-checkout "$repo" "$tmp/src-$case"
    git -C "$tmp/src-$case" checkout --quiet --detach "$rev"
    python3 - "$tmp/src-$case" "$tmp/step-$case.sh" <<'PY'
from pathlib import Path
import sys
source = Path(sys.argv[1], ".github/workflows/repository-map.yml").read_text().splitlines()
start=source.index("      - name: Build non-authoritative repository map")
pos=source.index("        run: |",start)+1
end=next(i for i in range(pos,len(source)) if source[i].startswith("      - name:"))
Path(sys.argv[2]).write_text("\n".join(line[10:] for line in source[pos:end])+"\n")
PY
    rc=0
    (cd "$tmp/src-$case"; PATH="$tmp/venv/bin:$PATH" SOURCE_SHA="$rev" bash "$tmp/step-$case.sh" >"$tmp/workflow-$case.log" 2>&1) || rc=$?
    python3 -B "$here/evidence.py" "$tmp/src-$case" "$tmp/evidence-$case.json" >/dev/null
    python3 - "$here/evidence-$case.json" "$tmp/evidence-$case.json" "$case" "$rc" <<'PY'
import json,sys
expected,actual=(json.load(open(p)) for p in sys.argv[1:3])
for key in ("source_revision","source_sha256","git_tree_listing_sha256","generator","schema_version","generator_version","map_rows","parsed_rows","detail_page_count","rows"):
    assert expected[key]==actual[key],key
case=sys.argv[3];rc=int(sys.argv[4])
assert rc=={"a":1,"b":0}[case],(case,rc)
print(json.dumps({"case":case,"revision":actual["source_revision"],"workflow_build_step_exit":rc,
 "projection_equal":True,"parsed_rows":actual["parsed_rows"],"detail_pages":actual["detail_page_count"],
 "note":"Timestamp/root-dependent artifact bytes not asserted identical"}))
PY
done
