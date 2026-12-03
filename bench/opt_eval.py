"""Collect post-Round-7 benchmark samples with the frozen workloads and no time cutoff."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
if not (HERE / "runner.py").is_file():
    sys.path.insert(0, str(HERE.parent.parent))
import runner
import summary
from collect_formal import host_snapshot
from inputs import BENCH, ROOT, read_queries, reference_answers
from verify_round7 import DRIVER_SHA

YAN_SHA = "437289439235baac1f3fc8f540add7dd8f76ea5b4907b1ebe7d482831886d338"
HISTORY = BENCH / "results/raw.jsonl"
PLAIN = "query_plain"
PLURAL = ("query_plural_simple", "query_plural_complex")
LOAD = ("load_simple", "load_complex")
CORE = ("catalog.mbt", "errors.mbt", "mo", "plural", "fs", "adapters", "moon.mod", "moon.pkg")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def check_inputs(base, allowed, yan_zip):
    git("merge-base", "--is-ancestor", base, "HEAD")
    changed = set(git("diff", "--name-only", base, "--", *CORE).splitlines())
    if changed - set(allowed):
        raise ValueError(f"unexpected runtime changes: {sorted(changed - set(allowed))}")
    git("diff", "--exit-code", DRIVER_SHA, "--", "bench/driver", "bench/confirm",
        "bench/queries.json", "bench/evidence/calibration.json", "bench/page",
        "bench/moon.mod", "bench/moon.work")
    git("diff", "--exit-code", "97b11b9", "--", "bench/results",
        "bench/runner.py", "bench/summary.py", "bench/numeric_check.py")
    for form in runner.CATALOGS:
        reference_answers(form, read_queries())
    if digest(yan_zip) != YAN_SHA:
        raise ValueError(f"Yan 0.1.1 ZIP digest mismatch: {yan_zip}")
    extracted = BENCH / ".mooncakes/YanFangNie/moongettext"
    with ZipFile(yan_zip) as archive:
        for member in archive.namelist():
            if member.endswith((".mbt", "moon.pkg", "moon.mod")):
                if archive.read(member) != (extracted / member).read_bytes():
                    raise ValueError(f"extracted Yan source differs from the verified ZIP: {member}")
    for tool, args, version in [("moon", ["version", "--all"], "0.1.20261126"),
                                ("moonc", ["-v"], "1.0.0-rc1+3c0520448"),
                                ("moonrun", ["--version"], "0.1.20261126")]:
        output = subprocess.check_output([tool, *args], text=True)
        if version not in output:
            raise ValueError(f"incorrect frozen version: {output}")
        print(output.strip(), flush=True)
    print(f"Inputs verified. Runtime changes: {sorted(changed)}. Yan ZIP SHA-256 {YAN_SHA}", flush=True)


def artifacts(commands):
    return {target: digest(Path(command[0 if target == "native" else 1]))
            for target, command in commands.items()}


def stats(cell, *, reverse=False):
    if not cell.complete or len(cell.rows) != 20 or cell.failed_rows:
        raise ValueError(f"incomplete {cell.backend}/{cell.scenario}")
    paired = median(cell.differences()) * (-1 if reverse else 1)
    signs = cell.signs()[::-1] if reverse else cell.signs()
    samples = {lib: list(cell.values(lib).values()) for lib in runner.LIBS}
    return dict(pairs=cell.valid_count, batch_ops=cell.batch, unit="ns per operation",
                signs=signs, paired_median_ns=float(paired), paired_median_exact=str(paired),
                sides={lib: dict(median_ns=float(median(values)), min_ns=float(min(values)),
                                 max_ns=float(max(values))) for lib, values in samples.items()})


def summarize(path, cells, *, reverse=False):
    matrix = summary.read_matrix(path, formal=False)
    result = {}
    for target, case in cells:
        key = f"{target}/{case}"
        result[key] = stats(matrix[target, case], reverse=reverse)
        print(key, json.dumps(result[key]), flush=True)
    return result


def self_ab(path, before, after):
    config = json.loads(runner.FROZEN.read_bytes())
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for target in runner.TARGETS:
            cell = config["cells"][target][PLAIN]
            for pair in range(1, 11):
                order, libs = ("AB", runner.LIBS) if pair % 2 else ("BA", runner.LIBS[::-1])
                for side in libs:
                    is_old = side == "moonmo"
                    app = (before if is_old else after)[target]
                    row = runner.sample(app, target, PLAIN, "moonmo", pair, order,
                                        cell["batch_ops"], cell["checksum"])
                    # Use the validator's AB side identifiers and record the actual runtime separately.
                    row.update(lib=side, runtime="moonmo", variant="old" if is_old else "new")
                    runner.append(stream, row)
                    if "error" in row:
                        raise RuntimeError(row)
    return summarize(path, [(t, PLAIN) for t in runner.TARGETS], reverse=True)


def collect(directory, old_dir=None, label=None):
    directory = directory.resolve()
    if directory.is_relative_to(BENCH / "results"):
        raise ValueError("optimization collections belong outside Round 7 results")
    directory.mkdir(parents=True, exist_ok=True)
    meta = directory / "collection.json"
    raw = directory / "raw.jsonl"
    if meta.exists() or raw.exists():
        raise FileExistsError(directory)
    commands = runner.commands(runner.TARGETS)
    power = runner.power_scheme()
    record = dict(head=git("rev-parse", "HEAD"), candidate_catalog_sha256=digest(ROOT / "catalog.mbt"),
                  frozen_driver=DRIVER_SHA, candidate=label, power_scheme_before=power,
                  host_before=host_snapshot(), artifact_sha256=artifacts(commands),
                  start_utc=datetime.now(timezone.utc).isoformat(), cells={})
    started = perf_counter()
    files = []
    try:
        if old_dir is None:
            runner.collect(raw, formal=False)
            record["cells"].update(summarize(raw, [(t, s) for t in runner.TARGETS for s in runner.SCENARIOS]))
            for key, cell in record["cells"].items():
                _, scenario = key.split("/")
                positive, _, negative = cell["signs"]
                if ((scenario in PLURAL and positive < 9) or
                        (scenario in LOAD and positive >= 9)):
                    record.setdefault("guard_failures", []).append(key)
                if scenario == PLAIN and negative >= 9:
                    record.setdefault("plain_failures", []).append(key)
        else:
            old = {"native": [str((old_dir / "driver.exe").resolve())],
                   "wasm-gc": ["moonrun", str((old_dir / "driver.wasm").resolve()), "--"]}
            record["old_artifact_sha256"] = artifacts(old)
            record["self_ab_side_mapping"] = dict(moonmo="old", yan="new")
            path = directory / "plain.jsonl"
            files.append(path)
            runner.collect(path, scenarios=(PLAIN,), formal=False)
            record["cells"].update(summarize(path, [(t, PLAIN) for t in runner.TARGETS]))
            record["self_ab"] = self_ab(directory / "self-ab.jsonl", old, commands)
            history = summary.read_matrix(HISTORY, formal=False)
            for case in (*PLURAL, *LOAD):
                for target in runner.TARGETS:
                    path = directory / f"{target}-{case}.jsonl"
                    files.append(path)
                    runner.collect(path, targets=(target,), scenarios=(case,), formal=False)
                    record["cells"].update(summarize(path, [(target, case)]))
                    key = f"{target}/{case}"
                    current = record["cells"][key]
                    if case in PLURAL:
                        old_median = median(history[target, case].values("moonmo").values())
                        change = current["sides"]["moonmo"]["median_ns"] / float(old_median) - 1
                        current.update(round7_moonmo_median_ns=float(old_median), moonmo_relative_change=change)
                        print(f"{key} round 7 moonmo {float(old_median):.3f} ns/op, change {change:+.2%}"
                              + (" (>15% slower)" if change > 0.15 else ""), flush=True)
                    positive = current["signs"][0]
                    if (case in PLURAL and positive < 9) or (case in LOAD and positive >= 9):
                        record["guard_failure"] = key
                        print(f"Hard guard failed: {key}", flush=True)
                        break
                if "guard_failure" in record:
                    break
    finally:
        if files:
            # Q3 gates dictate a different chronology than the full matrix.
            # Each component was validated above, so preserve launch order in the aggregate.
            record["component_files"] = [file.name for file in files if file.is_file()]
            with raw.open("x", encoding="utf-8", newline="\n") as out:
                for file in files:
                    if file.is_file():
                        for line in file.read_bytes().splitlines():
                            runner.append(out, json.loads(line))
        record.update(wall_s=perf_counter() - started, end_utc=datetime.now(timezone.utc).isoformat(),
                      power_scheme_after=runner.power_scheme(), host_after=host_snapshot(),
                      artifact_sha256_after=artifacts(commands))
        if raw.is_file():
            record["raw_sha256"] = digest(raw)
        if (directory / "self-ab.jsonl").is_file():
            record["self_ab_sha256"] = digest(directory / "self-ab.jsonl")
        meta.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"Collection {meta} {digest(meta)}; power {power} -> {record['power_scheme_after']}; "
              f"CPU {record['host_before']} -> {record['host_after']}", flush=True)
    if power != record["power_scheme_after"]:
        raise RuntimeError("power scheme changed during collection")
    if record["artifact_sha256"] != record["artifact_sha256_after"]:
        raise RuntimeError("benchmark artifacts changed during collection")
    return 2 if any(key in record for key in ("guard_failure", "guard_failures", "plain_failures")) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    check = sub.add_parser("check-inputs")
    check.add_argument("--allowed-base", required=True)
    check.add_argument("--allow", action="append", default=[])
    check.add_argument("--yan-zip", type=Path, default=Path.home() / ".moon/registry/cache/YanFangNie/moongettext/0.1.1.zip")
    q3 = sub.add_parser("collect-q3")
    q3.add_argument("--out", type=Path, required=True)
    q3.add_argument("--old-artifacts", type=Path, required=True)
    q3.add_argument("--label", required=True)
    full = sub.add_parser("collect-full")
    full.add_argument("--out", type=Path, required=True)
    full.add_argument("--label")
    args = parser.parse_args()
    if args.action == "check-inputs":
        check_inputs(args.allowed_base, args.allow, args.yan_zip)
        return 0
    return collect(args.out, getattr(args, "old_artifacts", None), args.label)


if __name__ == "__main__":
    raise SystemExit(main())
