"""Compare the actual native and wasm-gc query streams, byte for byte."""

import hashlib
import json
import tempfile
from pathlib import Path

from oracle_diff import GOLDEN, run_target


def main():
    with tempfile.TemporaryDirectory() as directory:
        native_path = Path(directory) / "native.json"
        wasm_path = Path(directory) / "wasm-gc.json"
        run_target("native", native_path)
        run_target("wasm-gc", wasm_path)
        native = native_path.read_bytes()
        wasm = wasm_path.read_bytes()

    if native != wasm:
        offset = next((i for i, (a, b) in enumerate(zip(native, wasm)) if a != b),
                      min(len(native), len(wasm)))
        print(f"NATIVE == WASM: FAIL at byte {offset} (zero-based); "
              f"native={len(native)} bytes, wasm-gc={len(wasm)} bytes")
        return 1

    # A shared empty or truncated stream cannot pass the parity gate.
    rows = json.loads(native)
    expected = json.loads(GOLDEN.read_bytes())
    if not expected or len(rows) != len(expected):
        print(f"Incomplete output: expected {len(expected)} rows, found {len(rows)}")
        return 1
    print(f"NATIVE == WASM: PASS (0 diffs), {len(rows)} rows, {len(native)} bytes")
    print(f"SHA-256 {hashlib.sha256(native).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
