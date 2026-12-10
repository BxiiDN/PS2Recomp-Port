#!/usr/bin/env bash
# Recompile one PS2 ELF with PS2Recomp and stage the generated C++ into a
# PS2Recomp checkout so ps2EntryRunner can be built from it.
#
#   scripts/recompile.sh <elf> <workdir> [--toml FILE] [--recomp-bin DIR] [--repo DIR]
#
# <workdir> receives analyzed.toml (unless --toml is given), output/ and logs.
# It must live OUTSIDE this git repository for real games (see .gitignore).
set -euo pipefail

usage() { sed -n '2,10p' "$0"; exit 2; }
[ $# -ge 2 ] || usage
ELF=$(realpath "$1"); WORK=$2; shift 2
TOML=""; BIN=""; REPO=""
while [ $# -gt 0 ]; do
  case "$1" in
    --toml) TOML=$(realpath "$2"); shift 2 ;;
    --recomp-bin) BIN=$2; shift 2 ;;
    --repo) REPO=$2; shift 2 ;;
    *) usage ;;
  esac
done
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=$(command -v python3 || command -v python)
REPO=$(realpath "${REPO:-$ROOT/third_party/PS2Recomp}")
BIN=$(realpath "${BIN:-$ROOT/build/host}")

find_tool() {
  for c in "$BIN/$1/$2" "$BIN/$1/Release/$2.exe" "$BIN/$1/$2.exe"; do
    [ -x "$c" ] && { echo "$c"; return; }
  done
  echo "missing $2 under $BIN (build PS2Recomp first)" >&2; exit 1
}
ANALYZER=$(find_tool ps2xAnalyzer ps2_analyzer)
RECOMP=$(find_tool ps2xRecomp ps2_recomp)

mkdir -p "$WORK"; cd "$WORK"
ELF_NAME=$(basename "$ELF")
cp -f "$ELF" "./$ELF_NAME"

if [ -z "$TOML" ]; then
  echo "== ps2_analyzer $ELF_NAME"
  "$ANALYZER" "$ELF_NAME" analyzed.toml > analyze.log 2>&1 || { tail -40 analyze.log; exit 1; }
  TOML=$WORK/analyzed.toml
  "$PY" "$ROOT/scripts/bind_sdk_aliases.py" "$ELF_NAME" "$TOML" --call-list "$REPO/ps2xRuntime/include/ps2_call_list.h"
else
  # work on a copy whose input/output point into this workdir; a relative
  # ghidra_output is resolved against the original TOML's folder
  "$PY" - "$TOML" "$ELF_NAME" config.toml <<'PY'
import os, re, sys
src, elf, dst = sys.argv[1:]
base = os.path.dirname(os.path.abspath(src))
text = open(src, encoding="utf-8").read()
def setkey(t, key, val):
    pat = re.compile(r'^(\s*%s\s*=\s*)"[^"]*"' % key, re.M)
    return pat.sub(lambda m: m.group(1) + '"%s"' % val, t, count=1) if pat.search(t) else \
        t.replace("[general]", '[general]\n%s = "%s"' % (key, val), 1)
m = re.search(r'^\s*ghidra_output\s*=\s*"([^"]*)"', text, re.M)
if m and m.group(1) and not os.path.isabs(m.group(1)):
    text = setkey(text, "ghidra_output", os.path.join(base, m.group(1)).replace("\\", "/"))
text = setkey(setkey(text, "input", elf), "output", "./output/")
open(dst, "w", encoding="utf-8").write(text)
PY
  TOML=$WORK/config.toml
fi

echo "== ps2_recomp $(basename "$TOML")"
rm -rf output
set +e
"$RECOMP" "$TOML" > recomp.log 2>&1
rc=$?
set -e
sed -n '/PS2Recomp report/,$p' recomp.log
[ $rc -eq 0 ] || { echo "ps2_recomp failed ($rc)"; tail -40 recomp.log; exit 1; }
grep -q "Recompilation completed successfully" recomp.log

echo "== staging generated code into $REPO/ps2xRuntime"
RUNNER=$REPO/ps2xRuntime/src/runner
# generated files are tracked by a manifest so a later run can tell them apart
if [ -f "$RUNNER/.ps2x_generated" ]; then
  while read -r f; do rm -f "$RUNNER/$f"; done < "$RUNNER/.ps2x_generated"
fi
( cd output && ls *.cpp ) > "$RUNNER/.ps2x_generated"
cp output/*.cpp "$RUNNER/"
cp output/ps2_recompiled_functions.h output/ps2_recompiled_stubs.h "$REPO/ps2xRuntime/include/"
echo "staged $(wc -l < "$RUNNER/.ps2x_generated") generated files"
