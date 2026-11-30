#!/bin/sh
set -eu
cd "$(git rev-parse --show-toplevel)"
OUT=$(realpath -m "${1:?new output directory required}")
mkdir -p "$OUT"
test ! -e "$OUT/crap.json"
test -z "$(git status --porcelain --untracked-files=no)" || {
    echo "Commit tracked source before measuring" >&2
    exit 2
}
PY=${PYTHON:-python3}
"$PY" -B -m unittest discover -s qa/crap -p 'test_*.py'
cat > "$OUT/coverage.ini" <<'EOF'
[run]
branch = True
source = research/deepseek-harness
relative_files = True
[report]
omit = */test_*.py
EOF
export COVERAGE_FILE="$OUT/.coverage"
"$PY" -B -m coverage run --rcfile="$OUT/coverage.ini" -m unittest discover -s research/deepseek-harness -p 'test_*.py'
"$PY" -m coverage lcov --rcfile="$OUT/coverage.ini" -o "$OUT/python.lcov"
"$PY" -m coverage xml --rcfile="$OUT/coverage.ini" -o "$OUT/python.xml"
"$PY" -B qa/crap/report.py --lcov "$OUT/python.lcov" --out "$OUT/crap.json"
