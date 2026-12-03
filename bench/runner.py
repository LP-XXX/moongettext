"""Run one release process per observation. From any directory, use --help."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import subprocess
import time

from inputs import BENCH, ROOT, CATALOGS, read_queries, reference_answers

VERSION = "v3"
TARGETS = ("native", "wasm-gc")
LIBS = ("moonmo", "yan")
SCENARIOS = ("load_simple", "load_complex", "query_plain", "query_plural_simple",
             "query_plural_complex", "page_render")
PLAN = BENCH / "queries.json"
FROZEN = BENCH / "evidence" / "calibration.json"
CST = timezone(timedelta(hours=8))


def catalog_id(scenario):
    return "complex" if scenario.endswith("complex") else "simple"


def commands(targets):
    result = {}
    for target in targets:
        if target not in TARGETS:
            raise ValueError(f"unsupported target {target}")
        app = BENCH / "_build" / target / "release/build/LP-XXX/moonmo/bench/driver/driver"
        path = app.with_suffix(".exe" if target == "native" else ".wasm")
        if not path.is_file():
            raise FileNotFoundError(path)
        result[target] = [str(path)] if target == "native" else ["moonrun", str(path), "--"]
    return result


def build(targets):
    for target in targets:
        subprocess.run(["moon", "build", "--release", "--target", target], cwd=BENCH, check=True)


def utf16_length(string):
    return len(string.encode("utf-16-le")) // 2


def check_length(scenario, n, page_units):
    form = catalog_id(scenario)
    plain, plural = reference_answers(form, read_queries())
    if scenario.startswith("load"):
        return utf16_length(plain[0])
    if scenario == "page_render":
        return n * page_units
    seq = plain if scenario == "query_plain" else plural
    cycles, tail = divmod(n, len(seq))
    return cycles * sum(map(utf16_length, seq)) + sum(map(utf16_length, seq[:tail]))


def sample(command, backend, scenario, lib, pair, order, n, expected):
    form = catalog_id(scenario)
    spec = CATALOGS[form]
    timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    args = command + ["time", lib, scenario, str(ROOT / spec["path"]), str(PLAN), str(n)]
    row = dict(protocol_version=VERSION, backend=backend, catalog_id=form, catalog_sha256=spec["sha256"],
               scenario=scenario, lib=lib, pair_id=pair, order=order, batch_ops=n, elapsed_ns=None,
               checksum=None, peak_rss_mib=None, exit_code=None, timestamp_utc=timestamp)
    try:
        with subprocess.Popen(args, cwd=BENCH, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            row["pid"] = proc.pid
            stdout, stderr = proc.communicate()
            row["exit_code"] = proc.returncode
        if stderr:
            row["stderr"] = stderr.decode("utf-8", errors="replace")
        if proc.returncode:
            raise ValueError(f"child exited {proc.returncode}")
        data = json.loads(stdout)
        elapsed = data["elapsed_ns"]
        if elapsed <= 0 or int(elapsed) != elapsed:
            raise ValueError(f"invalid elapsed_ns {elapsed}")
        row.update(elapsed_ns=int(elapsed), checksum=data["checksum"])
        if data["batch_ops"] != n or row["checksum"] != expected:
            raise ValueError(f"invalid batch or checksum; expected {n} ops, checksum {expected}; got {data!r}")
    except (ValueError, KeyError, OSError, TypeError) as error:
        row["error"] = str(error)
        if "stdout" in locals():
            row["stdout"] = stdout.decode("utf-8", errors="replace")
    return row


def append(stream, row):
    stream.write(json.dumps(row, ensure_ascii=True) + "\n")
    stream.flush()
    os.fsync(stream.fileno())


def power_scheme():
    import re
    data = subprocess.check_output(["powercfg", "/getactivescheme"])
    return re.search(rb"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", data)[0].decode().lower()


def calibrate(page_file):
    page_units = utf16_length(page_file.read_bytes().decode("utf-8"))
    plan = read_queries()
    apps = commands(TARGETS)
    config = {"protocol_version": VERSION, "page_utf16_units": page_units, "cells": {}}
    with (BENCH / "evidence/calibration-attempts.jsonl").open("x", encoding="utf-8", newline="\n") as log:
        for backend, app in apps.items():
            config["cells"][backend] = {}
            for scenario in SCENARIOS:
                load = scenario.startswith("load")
                cycle = len(plan["plain"]) if scenario == "query_plain" else (
                    len(plan[catalog_id(scenario)]) if scenario.startswith("query_plural") else 1)
                n = 1 if load else (16 if scenario == "page_render" else cycle * 1024)
                for attempt in range(1, 12):
                    expected = check_length(scenario, n, page_units)
                    elapsed = []
                    for lib in LIBS:
                        row = sample(app, backend, scenario, lib, attempt, "AB", n, expected)
                        append(log, row)
                        if "error" in row:
                            raise RuntimeError(row)
                        elapsed.append(row["elapsed_ns"])
                    print("pilot", backend, scenario, n, elapsed, flush=True)
                    if load or min(elapsed) >= 100_000_000:
                        config["cells"][backend][scenario] = dict(batch_ops=n, pilot_ns=elapsed,
                                                                  checksum=expected)
                        break
                    # Aim above the floor so the same cycle-aligned batch tolerates variance.
                    scale = min(128, 150_000_000 / min(elapsed))
                    n = math.ceil(n * scale / cycle) * cycle
                else:
                    raise RuntimeError(f"batch calibration did not converge: {backend} {scenario}")
    with FROZEN.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(config, out, indent=2)
        out.write("\n")


def collect(path, targets=TARGETS, scenarios=SCENARIOS, formal=False):
    config = json.loads(FROZEN.read_bytes())
    apps = commands(targets)
    if formal and path.resolve() != (BENCH / "results/raw.jsonl").resolve():
        raise ValueError("formal data must use results/raw.jsonl")
    if not formal and path.resolve().is_relative_to(BENCH / "results"):
        raise ValueError("replication data belongs outside published results")
    scheme = power_scheme()
    if formal and scheme != "381b4222-f694-41f0-9685-ff5bb260df2e":
        raise RuntimeError(f"power scheme changed since freeze: {scheme}")
    print("power scheme before", scheme, flush=True)
    start = time.monotonic()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        for backend in targets:
            for scenario in scenarios:
                if formal and datetime.now(CST).strftime("%Y-%m-%d %H:%M") >= "2026-12-03 19:10":
                    print("time cutoff before opening", backend, scenario, flush=True)
                    return
                cell = config["cells"][backend][scenario]
                n = cell["batch_ops"]
                expected = check_length(scenario, n, config["page_utf16_units"])
                if expected != cell["checksum"]:
                    raise ValueError(f"frozen checksum mismatch: {backend} {scenario}")
                for pair in range(1, 11):
                    order, libs = ("AB", LIBS) if pair % 2 else ("BA", reversed(LIBS))
                    for lib in libs:
                        if formal and datetime.now(CST).strftime("%H:%M") >= "20:00":
                            print("20:00 cutoff", backend, scenario, pair, flush=True)
                            return
                        row = sample(apps[backend], backend, scenario, lib, pair, order, n, expected)
                        append(out, row)
                        if "error" in row:
                            raise RuntimeError(row)
                print(backend, scenario, "10/10", round(time.monotonic() - start, 3), "s", flush=True)
    after = power_scheme()
    print("power scheme after", after, flush=True)
    if after != scheme:
        raise RuntimeError("power scheme changed during collection")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    cmds.add_parser("build")
    cal = cmds.add_parser("calibrate")
    cal.add_argument("--page-file", type=Path, required=True)
    cmds.add_parser("collect")
    args = parser.parse_args()
    if args.action == "build":
        build(TARGETS)
    elif args.action == "calibrate":
        calibrate(args.page_file)
    else:
        collect(BENCH / "results/raw.jsonl", formal=True)
