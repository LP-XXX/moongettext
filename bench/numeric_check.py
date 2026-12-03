"""Independently check the printed median, extrema, rates and pair signs in a full report."""
import json
import re
from statistics import median


def check(raw, text):
    rows = [json.loads(line) for line in raw.read_bytes().splitlines()]
    checked = 0
    keys = set()
    for line in text.splitlines():
        parts = [x.strip() for x in line.strip("|").split("|")]
        if not line.startswith("|") or parts[0] not in ("native", "wasm-gc"):
            continue
        is_main = len(parts) == 12
        is_rate = len(parts) == 4 and parts[1].startswith("query_")
        if not (is_main or is_rate):
            continue
        target = parts[0]
        scenario = parts[2] if is_main else parts[1]
        raw_cell = [r for r in rows if r["backend"] == target and r["scenario"] == scenario]
        valid = [r for r in raw_cell if r["exit_code"] == 0 and "error" not in r]
        pairmap = {r["pair_id"]: {} for r in valid}
        sides = {"moonmo": [], "yan": []}
        hits = 0
        precision = (3 if scenario.startswith("query") else 6) if is_main else 1
        scale = 1 if scenario.startswith("query") else 1_000_000
        for r in valid:
            value = r["elapsed_ns"] / r["batch_ops"] / scale if is_main else 1e9 * r["batch_ops"] / r["elapsed_ns"]
            sides[r["lib"]].append(value)
            pairmap[r["pair_id"]][r["lib"]] = value
        for lib, col in (("moonmo", 6 if is_main else 2), ("yan", 7 if is_main else 3)):
            group = sides[lib]
            if group:
                printed = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", parts[col])]
                expected = (median(group), min(group), max(group))
                if len(printed) != 3 or any(abs(x-y) > 0.500001 * 10**-precision + 1e-12
                                           for x,y in zip(printed, expected)):
                    raise ValueError(f"independent range/median mismatch {target} {scenario} {lib}")
                hits += 3
        if is_main:
            paired = [p for p in pairmap.values() if len(p) == 2]
            diffs = [(p["moonmo"]-p["yan"]) * (1 if scenario.startswith("load") else -1) for p in paired]
            expected_signs = [sum(v > 0 for v in diffs), diffs.count(0), sum(v < 0 for v in diffs)]
            if diffs and abs(median(diffs)-float(parts[8])) > 0.500001 * 10**-precision + 1e-12:
                raise ValueError(f"independent paired median mismatch {target} {scenario}")
            if [int(x) for x in parts[9].split("/")] != expected_signs:
                raise ValueError(f"independent pair sign mismatch {target} {scenario}")
            pair_attempts = len({r["pair_id"] for r in raw_cell})
            if parts[4].split("；")[0] != f"{len(paired)}/{pair_attempts}":
                raise ValueError(f"independent pair count mismatch {target} {scenario}")
            if valid and any(r["batch_ops"] != int(parts[3]) for r in valid):
                raise ValueError(f"independent batch size mismatch {target} {scenario}")
            hits += 7
        key = (target, scenario, is_main)
        if key in keys:
            raise ValueError(f"repeated numeric table row {key}")
        keys.add(key)
        checked += hits
    if len(keys) != 18:
        raise ValueError(f"expected 12 main and 6 throughput rows, found {len(keys)}")
    print(f"Independent raw-to-printed audit: {len(keys)} rows, {checked} numeric fields, 0 conflicts")
