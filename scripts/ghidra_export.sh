#!/usr/bin/env bash
# Headless Ghidra function map for one PS2 ELF, with the EmotionEngine Reloaded
# language (r5900:LE:32:default) and PS2Recomp's ExportPS2Functions.java.
#
#   GHIDRA_INSTALL_DIR=/opt/ghidra scripts/ghidra_export.sh <elf> <outdir>
#
# Writes <outdir>/<name>.toml and <outdir>/<name>.csv. The ExportPS2Functions
# script asks for the TOML path then the CSV path; in headless mode Ghidra
# answers ask* prompts from the script arguments, in order.
set -euo pipefail
ELF=$(realpath "$1"); OUT=$(mkdir -p "$2" && realpath "$2")
ROOT=$(cd "$(dirname "$0")/.." && pwd)
: "${GHIDRA_INSTALL_DIR:?set GHIDRA_INSTALL_DIR}"
NAME=$(basename "$ELF"); NAME=${NAME%.*}
PROJ=$(mktemp -d)
"$GHIDRA_INSTALL_DIR/support/analyzeHeadless" "$PROJ" ps2x \
  -import "$ELF" -processor "r5900:LE:32:default" \
  -scriptPath "$ROOT/third_party/PS2Recomp/ps2xRecomp/tools/ghidra" \
  -postScript ExportPS2Functions.java "$OUT/$NAME.toml" "$OUT/$NAME.csv" \
  -deleteProject 2>&1 | tee "$OUT/ghidra.log" | grep -E "INFO  (Import|ANALYZING|SCRIPT)|ERROR|Exception" || true
rm -rf "$PROJ"
test -s "$OUT/$NAME.toml" && test -s "$OUT/$NAME.csv" || { echo "export failed"; tail -60 "$OUT/ghidra.log"; exit 1; }
echo "functions in map: $(($(wc -l < "$OUT/$NAME.csv") - 1))"
head -20 "$OUT/$NAME.csv"
