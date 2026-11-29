#!/bin/sh
set -eu
cd "$(git rev-parse --show-toplevel)"
out=$(realpath "${1:?fresh output directory required}")
: "${CRAPPER_SOURCE:?path to pinned crapper checkout required}"
test "$(git -C "$CRAPPER_SOURCE" rev-parse HEAD)" = fdd0c01387e4211c74b23c2cdd11c06d90883838
test -z "$(git -C "$CRAPPER_SOURCE" status --porcelain)"
test -z "$(git status --porcelain --untracked-files=no)"
mkdir -p "$out"
test -z "$(ls -A "$out")"
sources=$(PYTHONPATH=qa/crap python -c 'from pathlib import Path; from report import source_roots; print(source_roots(Path.cwd()))')
export COVERAGE_RCFILE="$out/coverage.ini"
cat >"$COVERAGE_RCFILE" <<CFG
[run]
branch = True
source = $sources
omit = */test_*.py, */tests/*
patch = subprocess
parallel = True
relative_files = True
data_file = $out/.coverage
CFG
export PYTHONPATH="$CRAPPER_SOURCE/src"
python -m unittest discover -s qa/crap -v
export PYTHONPATH="$PWD/src"
./tools/dev/unit --coverage >"$out/tests.log" 2>&1 || {
    cat "$out/tests.log"
    exit 1
}
tail -5 "$out/tests.log"
python -m coverage combine
python -m coverage lcov -o "$out/python.lcov"
python -m coverage json -o "$out/python.json"
export PYTHONPATH="$CRAPPER_SOURCE/src"
python qa/crap/report.py --root "$PWD" --python-lcov "$out/python.lcov" --output "$out/report.json" >"$out/summary.txt"
cat "$out/summary.txt"
# Cobertura for Sonar: retain the same measured data and repository-relative filenames.
# Preserve source discovery, including zero-coverage modules.
python qa/crap/sonar_scope.py --evidence "$out" --expected-sha "$(git rev-parse HEAD)" --export
