#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
root=$PWD
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

moon run --target native examples/demo
echo '[5/6] Compare the complete query output files'
for target in native wasm-gc; do
  moon run --target "$target" fs/oracle -- "$root/fixtures" "$scratch/$target.json"
done
test -s "$scratch/native.json"
cmp "$scratch/native.json" "$scratch/wasm-gc.json"
echo 'NATIVE == WASM: PASS (0 diffs)'

echo '[6/6] Run all target suites, including the committed golden assertions'
for target in native wasm wasm-gc; do
  echo "  Testing $target"
  moon test --target "$target"
done

oracle='SKIP (Python 3 unavailable; committed golden checks passed)'
for interpreter in python3 python; do
  if command -v "$interpreter" >/dev/null && "$interpreter" -c 'import sys; sys.exit(sys.version_info.major != 3)' >/dev/null 2>&1; then
    "$interpreter" scripts/oracle_diff.py --check
    oracle=PASS
    break
  fi
done
echo "SUMMARY: 6/6 steps PASS | native, wasm, wasm-gc PASS | live Oracle: $oracle"
