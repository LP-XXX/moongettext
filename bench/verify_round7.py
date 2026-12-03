"""Verify the Round 7 report, the rendered pages and freshly executed paired workloads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter

from inputs import BENCH, ROOT, BASE, check_inputs
from runner import FROZEN, TARGETS, SCENARIOS, VERSION, build, collect, commands, check_length
import page_evidence
import numeric_check
import crossings
import summary

RESULTS = BENCH / "results"
PAGE = BENCH / "evidence/page-final"
DRIVER_SHA = "170214dbae0abf600b04350c356b8171c1b7a2cc"


def check_frozen():
    check_inputs()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    subprocess.run(["git", "merge-base", "--is-ancestor", DRIVER_SHA, head], cwd=ROOT, check=True)
    subprocess.run(["git", "diff", "--exit-code", DRIVER_SHA, "--", "bench/driver", "bench/confirm",
                    "bench/queries.json", "bench/moon.mod", "bench/moon.work", "bench/page",
                    "bench/evidence/calibration.json"], cwd=ROOT, check=True)
    cfg = json.loads(FROZEN.read_bytes())
    if cfg["protocol_version"] != VERSION:
        raise ValueError("unexpected calibration version")
    for target in TARGETS:
        for scenario in SCENARIOS:
            cell = cfg["cells"][target][scenario]
            if ((scenario.startswith("load") and cell["batch_ops"] != 1)
                    or (not scenario.startswith("load") and min(cell["pilot_ns"]) < 100_000_000)
                    or check_length(scenario, cell["batch_ops"], cfg["page_utf16_units"]) != cell["checksum"]):
                raise ValueError(f"frozen cell mismatch {target} {scenario}")
    evidence = json.loads((PAGE / "page.json").read_bytes())
    if hashlib.sha256(page_evidence.TEMPLATE.read_bytes()).hexdigest() != evidence["template_sha256"]:
        raise ValueError("page template mismatch")
    print("Verified baseline", BASE, "and frozen driver", DRIVER_SHA, flush=True)


def page_table():
    data = json.loads((PAGE / "page.json").read_bytes())
    rows = ["<!-- perf7:page-begin -->", "### 整页与翻译轨迹", "",
            "|后端|库|UTF-8 字节|完整输出 SHA-256|轨迹 SHA-256|每页调用/命中/缺键|第 1 / 第 3 / 正式批回调次数|",
            "|---|---|---:|---|---|---|---|"]
    for r in data["outputs"]:
        c = r["batch_callback_counts"]
        rows.append(f"|{r['backend']}|{r['lib']}|{r['utf8_bytes']}|{r['html_sha256']}|{r['trace_sha256']}|"
                    f"{r['calls_per_page']}/{r['hits']}/{r['misses']}|{c[0]} / {c[2]} / {c[3]}|")
    return "\n".join(rows + ["", "<!-- perf7:page-end -->"])


def blocks(raw):
    return [summary.render(raw).strip(), crossings.render(raw, Path(raw).with_name("crossings.jsonl")).strip(),
            page_table()]


def verify_report(raw, report):
    record = json.loads(raw.with_name("collection.json").read_bytes())
    if hashlib.sha256(raw.read_bytes()).hexdigest() != record["raw_sha256"]:
        raise ValueError("published raw sample digest differs from the collection record")
    text = report.read_text(encoding="utf-8")
    for block in blocks(raw):
        start, end = block.splitlines()[0], block.splitlines()[-1]
        if text.count(start) != 1 or text.count(end) != 1:
            raise ValueError(f"missing or repeated report delimiters {start}, {end}")
        actual = text[text.index(start):text.index(end) + len(end)]
        if actual != block:
            raise ValueError(f"report differs from recomputation at {start}")
    numeric_check.check(raw, text)
    print("Report recomputation: 0 differences across all generated tables", flush=True)


def verify_page(targets):
    build(targets)
    frozen = json.loads(FROZEN.read_bytes())["cells"]
    expected = json.loads((PAGE / "page.json").read_bytes())
    with tempfile.TemporaryDirectory(prefix="moonmo-perf7-pages-") as directory:
        dest = Path(directory)
        fresh = page_evidence.verify(commands(targets), dest,
                                     {t: frozen[t]["page_render"]["batch_ops"] for t in targets})
        expected["outputs"] = [row for t in targets for row in expected["outputs"] if row["backend"] == t]
        if fresh != expected:
            raise ValueError("re-rendered page manifest differs from published evidence")
        for r in fresh["outputs"]:
            filename = f"{r['backend']}-{r['lib']}.html"
            if (dest / filename).read_bytes() != (PAGE / filename).read_bytes():
                raise ValueError(f"byte mismatch: {filename}")
            print(filename, r["utf8_bytes"], r["html_sha256"], r["trace_sha256"], flush=True)


def rerun(targets, profile):
    build(targets)
    plan = json.loads((RESULTS / "profile.json").read_bytes())
    scenes = SCENARIOS if profile == "full" else plan["scenarios"]
    folder = BENCH / "_build" / "perf7-verification"
    folder.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="replication-", dir=folder)) / "raw.jsonl"
    started = perf_counter()
    directions = {}
    if scenes:
        collect(dest, targets, scenes)
        cells = summary.read_matrix(dest, formal=False)
        for target in targets:
            for scenario in scenes:
                cell = cells[target, scenario]
                directions[f"{target}/{scenario}"] = dict(signs=cell.signs(), label=summary.speed_label(cell))
                if not cell.complete:
                    raise ValueError(f"incomplete replication: {target} {scenario}")
    print(json.dumps(dict(profile=profile, backends=targets, scenarios=scenes,
                          completed_cells=len(targets)*len(scenes), pairs_per_cell=10, replication_directions=directions,
                          collection_wall_s=round(perf_counter()-started, 6),
                          replication_raw=str(dest) if scenes else None)), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check-inputs")
    stats = sub.add_parser("summarize")
    stats.add_argument("--raw", type=Path, required=True)
    stats.add_argument("--check-report", type=Path)
    for name in ("verify-page", "rerun"):
        mode = sub.add_parser(name)
        mode.add_argument("--backends", default=",".join(TARGETS))
        if name == "rerun":
            mode.add_argument("--profile", choices=["10min", "full"], required=True)
    args = parser.parse_args()
    if args.action == "check-inputs":
        check_frozen()
    elif args.action == "summarize":
        if args.check_report:
            verify_report(args.raw, args.check_report)
        else:
            print("\n\n".join(blocks(args.raw)))
    else:
        targets = args.backends.split(",")
        if not targets or len(set(targets)) != len(targets) or set(targets) - set(TARGETS):
            parser.error("select native,wasm-gc once each")
        if args.action == "verify-page":
            verify_page(targets)
        else:
            rerun(targets, args.profile)


if __name__ == "__main__":
    main()
