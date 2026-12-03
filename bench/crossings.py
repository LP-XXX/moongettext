"""Measure predeclared native load+query crossover checks and render all attempts."""
from datetime import datetime, timezone
import json
from pathlib import Path
import statistics
import subprocess

from inputs import BENCH, ROOT, CATALOGS
from runner import CST, LIBS, PLAN, VERSION, append, check_length


def probes(raw):
    from summary import eligible_native_crossings
    return eligible_native_crossings(raw)


def measure(raw, output):
    plan = probes(raw)
    print("eligible native crossing checks", plan, flush=True)
    spec = BENCH / "_build/native/release/build/LP-XXX/moonmo/bench/confirm/confirm.exe"
    with Path(output).open("x", encoding="utf-8", newline="\n") as stream:
        for case in plan:
            cat = CATALOGS[case["catalog_id"]]
            for side in ("low", "high"):
                if datetime.now(CST).strftime("%Y-%m-%d %H:%M") >= "2026-12-03 19:30":
                    return
                n = case[side]
                expected = check_length(case["scenario"], n, 0)
                for pair in range(1, 11):
                    order = "AB" if pair % 2 else "BA"
                    for lib in LIBS if pair % 2 else LIBS[::-1]:
                        args = [str(spec), lib, case["scenario"], str(ROOT / cat["path"]), str(PLAN), str(n)]
                        stamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
                        with subprocess.Popen(args, cwd=BENCH, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
                            data, err = process.communicate()
                        row = dict(protocol_version=VERSION, backend="native", catalog_id=case["catalog_id"],
                                   catalog_sha256=cat["sha256"], scenario=case["scenario"], side=side, n_star=case["n_star"],
                                   lib=lib, pair_id=pair, order=order, batch_ops=n, timestamp_utc=stamp,
                                   pid=process.pid, peak_rss_mib=None, checksum=None, elapsed_ns=None,
                                   exit_code=process.returncode)
                        try:
                            result = json.loads(data)
                            row.update(elapsed_ns=result["elapsed_ns"], checksum=result["checksum"])
                            if (row["exit_code"] or result["batch_ops"] != n or row["checksum"] != expected
                                    or row["elapsed_ns"] <= 0):
                                raise ValueError("total-time result failed validation")
                        except (ValueError, KeyError) as exc:
                            row.update(error=str(exc), stderr=err.decode(errors="replace"), stdout=data.decode(errors="replace"))
                        append(stream, row)
                        if "error" in row:
                            raise ValueError(row)
                print("crossing", case["scenario"], side, n, "10/10", flush=True)


def render(raw, path):
    plan = probes(raw)
    rows = [json.loads(line) for line in Path(path).read_bytes().splitlines()]
    observed = 0
    lines = ["<!-- perf7:crossings-begin -->", "### 交叉点两侧的连续总耗时", ""]
    if not plan:
        lines.append("按冻结的符号、方向稳定性和首查判据，native 查询没有符合两侧核验条件的交叉点。")
    for case in plan:
        lines += [f"**native / {case['scenario']}，模型交叉点 {case['n_star']} 次。**", "",
                  "|侧|查询次数|有效对/尝试对|moonmo 总耗时 μs，中位 [min,max]|Yan 总耗时 μs，中位 [min,max]|配对差 A−B μs，中位|正/零/负|",
                  "|---|---:|---:|---:|---:|---:|---|"]
        signs = []
        for side in ("low", "high"):
            n = case[side]
            selected = [r for r in rows if r["scenario"] == case["scenario"] and r["side"] == side]
            observed += len(selected)
            samples = {}
            for idx, r in enumerate(selected):
                pair = idx // 2 + 1
                libs = LIBS if pair % 2 else LIBS[::-1]
                cat = CATALOGS[case["catalog_id"]]
                if (r["pair_id"] != pair or r["lib"] != libs[idx % 2] or r["batch_ops"] != n
                        or r["order"] != ("AB" if pair % 2 else "BA") or r["backend"] != "native"
                        or r["catalog_id"] != case["catalog_id"] or r["catalog_sha256"] != cat["sha256"]
                        or r["n_star"] != case["n_star"] or r["protocol_version"] != VERSION or pair > 10):
                    raise ValueError("invalid crossover record")
                if r["exit_code"] == 0 and "error" not in r:
                    if r["checksum"] != check_length(case["scenario"], n, 0) or r["elapsed_ns"] <= 0:
                        raise ValueError("invalid crossover checksum or elapsed time")
                    samples.setdefault(pair, {})[r["lib"]] = r["elapsed_ns"] / 1000
            pairs = [p for p in samples.values() if len(p) == 2]
            attempts = len(set(r["pair_id"] for r in selected))
            if len(pairs) != 10:
                lines.append(f"|{side}|{n}|INCOMPLETE ({len(pairs)}/10)，尝试 {attempts}|—|—|—|—|")
                signs.append(0)
                continue
            def describe(lib):
                values = [p[lib] for p in pairs]
                return f"{statistics.median(values):.3f} [{min(values):.3f}, {max(values):.3f}]"
            delta = [p["moonmo"] - p["yan"] for p in pairs]
            pos, neg = sum(v > 0 for v in delta), sum(v < 0 for v in delta)
            signs.append(1 if pos >= 9 else -1 if neg >= 9 else 0)
            lines.append(f"|{side}|{n}|10/10|{describe('moonmo')}|{describe('yan')}|{statistics.median(delta):.3f}|{pos}/{10-pos-neg}/{neg}|")
        required = [1,-1] if case["direction"] == "forward" else [-1,1]
        verified = signs == required and case["low"] < case["n_star"] < case["high"]
        lines += ["", "两侧实测确认方向翻转，精确交叉次数仍为模型估计。" if verified else "模型估计，实测未确认。", ""]
    if observed != len(rows):
        raise ValueError("unexpected crossover rows")
    return "\n".join(lines + ["", "<!-- perf7:crossings-end -->"])


if __name__ == "__main__":
    measure(BENCH / "results/raw.jsonl", BENCH / "results/crossings.jsonl")
