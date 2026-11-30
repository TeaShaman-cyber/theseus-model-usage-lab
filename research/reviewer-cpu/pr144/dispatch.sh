#!/bin/sh
# Exact conditional logic from Model Usage commits 64bf6e0 and cec639c.
# External git/check commands represented by fixed success/observable stubs.
set -eu
SPECD_DIFF_BASE=$2
git() { printf '%s' validsha; }
case "$1" in
 old)
  if [ "$SPECD_DIFF_BASE" = "0000000000000000000000000000000000000000" ]; then
    SPECD_DIFF_BASE="$(git merge-base HEAD origin/main)"
    export SPECD_DIFF_BASE
  fi ;;
 new)
  if [ -z "$SPECD_DIFF_BASE" ] || [ "$SPECD_DIFF_BASE" = "0000000000000000000000000000000000000000" ]; then
    SPECD_DIFF_BASE="$(git merge-base HEAD origin/main)"
    export SPECD_DIFF_BASE
  fi ;;
 *) exit 2 ;;
esac
if [ -n "${SPECD_DIFF_BASE:-}" ]; then
  printf RUN
fi
