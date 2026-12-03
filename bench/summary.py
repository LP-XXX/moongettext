"""Rebuild the round-seven report from one JSON line per attempted process."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from fractions import Fraction
import json
from math import ceil
from pathlib import Path
from statistics import median

from inputs import BENCH, CATALOGS, require
from runner import CST, FROZEN, LIBS, SCENARIOS, TARGETS, VERSION, catalog_id, check_length


@dataclass
class Cell:
    backend: str
    scenario: str
    batch: int
    rows: list[dict] = field(default_factory=list)

    @property
    def attempts(self):
        """Pairs opened, including the last interrupted pair."""
        return len({row["pair_id"] for row in self.rows})

    @property
    def failed_rows(self):
        return [row for row in self.rows if row.get("error") or row["exit_code"] != 0]

    def values(self, lib):
        return {row["pair_id"]: Fraction(row["elapsed_ns"], self.batch)
                for row in self.rows
                if row["lib"] == lib and not row.get("error") and row["exit_code"] == 0}

    def differences(self):
        a, b = (self.values(lib) for lib in LIBS)
        sign = 1 if self.scenario.startswith("load_") else -1
        return [sign * (a[i] - b[i]) for i in sorted(a.keys() & b.keys())]

    @property
    def valid_count(self):
        return len(self.differences())

    @property
    def complete(self):
        return self.valid_count == 10

    def signs(self):
        diffs = self.differences()
        return sum(d > 0 for d in diffs), diffs.count(0), sum(d < 0 for d in diffs)

    def direction(self):
        positive, _, negative = self.signs()
        if self.complete and max(positive, negative) >= 9:
            return 1 if positive > negative else -1
        return 0


def read_matrix(raw_path, *, formal=True):
    """Validate each recorded launch, then return all twelve cells, including missing cells."""
    config = json.loads(FROZEN.read_bytes())
    require(config["protocol_version"] == VERSION, "frozen protocol version mismatch")
    keys = [(target, case) for target in TARGETS for case in SCENARIOS]
    matrix = {}
    checksums = {}
    for target, case in keys:
        options = config["cells"][target][case]
        batch = options["batch_ops"]
        expected = check_length(case, batch, config["page_utf16_units"])
        require(expected == options["checksum"], f"{target}/{case}: frozen checksum mismatch")
        matrix[target, case] = Cell(target, case, batch)
        checksums[target, case] = expected

    previous_cell = -1
    previous_time = None
    launches = set()
    required = {"protocol_version", "backend", "catalog_id", "catalog_sha256", "scenario",
                "lib", "pair_id", "order", "batch_ops", "elapsed_ns", "checksum",
                "peak_rss_mib", "exit_code", "timestamp_utc"}
    with Path(raw_path).open(encoding="utf-8") as stream:
        for lineno, line in enumerate(stream, 1):
            try:
                row = json.loads(line)
                require(isinstance(row, dict) and required <= row.keys(), "missing observation fields")
                key = row["backend"], row["scenario"]
                current = keys.index(key)
                cell = matrix[key]
                require(current >= previous_cell, "cell order regressed")
                require(row["protocol_version"] == VERSION, "protocol version mismatch")
                form = catalog_id(cell.scenario)
                require((row["catalog_id"], row["catalog_sha256"]) == (form, CATALOGS[form]["sha256"]),
                        "catalog identity mismatch")
                require(type(row["batch_ops"]) is int and row["batch_ops"] == cell.batch,
                        "frozen batch size mismatch")
                slot = len(cell.rows)
                pair = slot // 2 + 1
                order = "AB" if pair % 2 else "BA"
                lib = LIBS[slot % 2] if pair % 2 else LIBS[1 - slot % 2]
                require(pair <= 10 and type(row["pair_id"]) is int and
                        (row["pair_id"], row["order"], row["lib"]) == (pair, order, lib),
                        "skipped, duplicate or out-of-order observation")
                timestamp = datetime.fromisoformat(row["timestamp_utc"])
                require(timestamp.utcoffset() == timedelta(0), "expected a UTC timestamp")
                require(previous_time is None or timestamp >= previous_time, "timestamp order regressed")
                if formal:
                    local = timestamp.astimezone(CST)
                    require(local.date().isoformat() == "2026-12-03" and local.hour < 20,
                            "outside formal collection date or time")
                    require(slot > 0 or (local.hour, local.minute) < (19, 10),
                            "cell opened after frozen matrix stop rule")
                require(row["peak_rss_mib"] is None, "memory collection was omitted in this protocol")
                exit_code = row["exit_code"]
                require(exit_code is None or type(exit_code) is int, "invalid exit status")
                if exit_code is not None:
                    require(type(row.get("pid")) is int and row["pid"] > 0, "missing child PID")
                    identity = row["pid"], timestamp
                    require(identity not in launches, "repeated process identity")
                    launches.add(identity)
                if exit_code is None:
                    require(bool(row.get("error")), "missing explanation for unlaunched child")
                if exit_code == 0 and not row.get("error"):
                    require(type(row["elapsed_ns"]) is int and row["elapsed_ns"] > 0, "invalid elapsed time")
                    require(type(row["checksum"]) is int and row["checksum"] == checksums[key],
                            "unflagged checksum mismatch")
                cell.rows.append(row)
                previous_cell, previous_time = current, timestamp
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"{raw_path}:{lineno}: {error}") from error
    return matrix


def first_groups():
    data = json.loads((BENCH / "evidence/q1-probes.json").read_bytes())
    groups = {}
    for group in data["first"]:
        key = group["backend"], group["catalog"], group["kind"], group["lib"]
        require(key not in groups and len(group["readings"]) == 10, f"invalid first-lookup group {key}")
        threshold = max(5000, 5 * data["clock"][key[0]]["min_positive_ns"])
        count = sum(r["first_ns"] - r["second_ns"] > threshold and r["first_ns"] > 2 * r["second_ns"]
                    for r in group["readings"])
        require(count == group["over_threshold"], f"first-lookup count mismatch for {key}")
        groups[key] = group
    expected = {(t, c, k, lib) for t in TARGETS for c in CATALOGS
                for k in ("plain", "plural") for lib in LIBS}
    require(groups.keys() == expected, "incomplete first-lookup diagnostics")
    return groups


def model(matrix, cell, groups):
    case = cell.scenario
    if case.startswith("load_"):
        return "见同目录查询或页面行", None
    form = catalog_id(case)
    load = matrix[cell.backend, "load_" + form]
    if not cell.complete or not load.complete:
        return "N/A（配对未齐）", None
    kinds = ("plain", "plural") if case == "page_render" else (
        ("plain",) if case == "query_plain" else ("plural",))
    if any(groups[cell.backend, form, k, lib]["over_threshold"] >= 9 for k in kinds for lib in LIBS):
        return "N/A（首查有额外代价，见首查总成本表）", None
    lsign, qsign = load.direction(), cell.direction()
    if not lsign or not qsign:
        return "N/A（方向未稳定分辨，不报回本点）", None
    if lsign < 0 < qsign:
        return "N/A（加载与查询均不慢，从首次加载起即不劣）", None
    if lsign > 0 > qsign:
        return "N/A（加载与查询均不快，无正回本点，全程不占优）", None
    n = ceil(abs(median(load.differences()) / median(cell.differences())))
    unit = "页" if case == "page_render" else "次"
    direction = "forward" if lsign > 0 else "reverse"
    if direction == "forward":
        message = f"{n} {unit}（模型估计，实测未确认）"
    else:
        message = f"N/A（反向交叉约 {n} {unit}，此前启动占优，超过后失去优势；模型估计，实测未确认）"
    return message, {"scenario": case, "catalog_id": form, "n_star": n, "direction": direction,
                     "low": max(1, n // 2), "high": max(n + 1, 2 * n)}


def eligible_native_crossings(raw_path):
    matrix = read_matrix(raw_path)
    groups = first_groups()
    eligible = []
    for cell in matrix.values():
        if cell.backend == "native" and cell.scenario.startswith("query_"):
            _, candidate = model(matrix, cell, groups)
            if candidate:
                eligible.append(candidate)
    return eligible

def shown(number, decimals):
    return f"{float(number):.{decimals}f}"


def spread(values, decimals):
    values = list(values)
    if not values:
        return "—"
    return (f"{shown(median(values), decimals)} "
            f"[{shown(min(values), decimals)}, {shown(max(values), decimals)}]")


def speed_label(cell):
    if not cell.complete:
        return f"INCOMPLETE ({cell.valid_count}/10)"
    direction = cell.direction()
    if not direction:
        return "本次未分辨出稳定方向差异"
    faster = direction < 0 if cell.scenario.startswith("load_") else direction > 0
    return "moonmo 稳定较快" if faster else "moonmo 稳定较慢"


def render(raw_path, *, formal=True):
    """Return the complete deterministic Markdown block, including its boundary markers."""
    matrix = read_matrix(raw_path, formal=formal)
    groups = first_groups()
    rows = [r for c in matrix.values() for r in c.rows]
    lines = [
        "<!-- perf7:begin -->",
        "### 正式配对结果",
        "",
        f"完成 {sum(c.complete for c in matrix.values())}/12 格，"
        f"共记录 {len(rows)} 次进程启动尝试，其中 {sum(len(c.failed_rows) for c in matrix.values())} 次失败。",
        "每侧给出进程级中位数和观察全距 [min, max]。"
        "全距仅描述样本范围，不代表 95% 置信区间。差值按同一对的两侧计算后再取中位数。"
        "加载差为 moonmo 减 Yan，热查询及页面差为 Yan 减 moonmo。"
        "方向列依次给出正、零、负对数，至少 9/10 对同向才判定稳定。",
        "",
        "原始记录见 [raw.jsonl](../bench/results/raw.jsonl)。按表中 backend 与 scenario 筛选，"
        "再用 lib、pair_id、order 定位相邻的两次独立启动。"
        "有效/尝试指配对数，A、B 指可用的单侧进程数。",
        "",
        "| backend | 目录（译项数/字节数） | scenario | batch_ops | 有效/尝试；A,B | 单位 | "
        "moonmo 中位数 [min, max] | Yan 中位数 [min, max] | 配对差中位数 | 正/零/负 | 方向 | 回本点 |",
        "|---|---|---|---:|---|---|---:|---:|---:|---|---|---|",
    ]
    for cell in matrix.values():
        case = cell.scenario
        query = case.startswith("query_")
        unit = "ns/次" if query else ("ms/页" if case == "page_render" else "ms/目录")
        divisor, digits = (1, 3) if query else (1_000_000, 6)
        a, b = (cell.values(lib).values() for lib in LIBS)
        form = catalog_id(case)
        diffs = cell.differences()
        delta = shown(median(diffs) / divisor, digits) if diffs else "—"
        counts = "/".join(map(str, cell.signs()))
        breakeven, _ = model(matrix, cell, groups)
        lines.append(f"| {cell.backend} | {form}（5/{CATALOGS[form]['bytes']}） | {case} | {cell.batch} | "
                     f"{cell.valid_count}/{cell.attempts}；{len(a)},{len(b)} | {unit} | "
                     f"{spread((v / divisor for v in a), digits)} | {spread((v / divisor for v in b), digits)} | "
                     f"{delta} | {counts} | {speed_label(cell)} | {breakeven} |")
    lines += [
        "",
        "query_plain 固定 80% 命中、20% 缺键。page_render 每页调用 5 次，"
        "命中 4 次、缺键 1 次，输出 357 UTF-8 字节。两份目录的键相同，文本内容及长度有差异。"
        "热查询数字是整批摊销均值，不是单次请求的分位延迟。",
        "",
        "回本点依据本表的配对差中位数，按同目标、同目录换为纳秒后计算，向上取整。"
        "页面用实测整页差。模型列仅使用主矩阵，交叉点实测若已执行，另见交叉点表。"
        "两份目录各自只有 5 个译项，此处没有生产生命周期长度的观测。",
        "",
        "### 热查询吞吐（次/秒）",
        "",
        "先对每次独立进程计算 batch_ops × 10⁹ / elapsed_ns，再对各侧的进程值取中位数和观察全距。",
        "",
        "| backend | scenario | moonmo 中位数 [min, max] | Yan 中位数 [min, max] |",
        "|---|---|---:|---:|",
    ]
    for cell in matrix.values():
        if cell.scenario.startswith("query_"):
            columns = [spread((1_000_000_000 / x for x in cell.values(lib).values()), 1) for lib in LIBS]
            lines.append(f"| {cell.backend} | {cell.scenario} | {columns[0]} | {columns[1]} |")
    lines += [
        "",
        "### wasm-gc 加载及前两次查询的诊断总成本（ms）",
        "",
        "这些 Q1 诊断在正式采样前完成。每个进程加载一次，并对同一键连续查询两次。"
        "先将同一进程的三段耗时相加，再按组取中位数与观察全距。"
        "首查额外代价可能包含宿主首次执行成本，故 wasm-gc 不外推回本点。"
        "原始记录见 [q1-probes.json](../bench/evidence/q1-probes.json)。",
        "",
        "| 目录 | 查询 | 库 | 超阈进程数 | 加载 + 首查 + 次查中位数 [min, max] |",
        "|---|---|---|---:|---:|",
    ]
    for (target, form, kind, lib), group in groups.items():
        if target == "wasm-gc":
            totals = [(r["load_ns"] + r["first_ns"] + r["second_ns"]) / 1_000_000
                      for r in group["readings"]]
            lines.append(f"| {form} | {kind} | {lib} | {group['over_threshold']}/10 | {spread(totals, 6)} |")
    failed = [r for cell in matrix.values() for r in cell.failed_rows]
    if failed:
        lines += ["", "### 失败尝试", "", "| backend | scenario | pair_id | lib | exit_code | 错误 |",
                  "|---|---|---:|---|---:|---|"]
        for r in failed:
            message = str(r.get("error") or r.get("stderr") or "子进程未成功退出")
            message = message.replace("|", "&#124;").replace("\n", " ").replace("\r", " ")
            lines.append(f"| {r['backend']} | {r['scenario']} | {r['pair_id']} | {r['lib']} | "
                         f"{r['exit_code']} | {message} |")
    lines += ["", "<!-- perf7:end -->"]
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    print(render(parser.parse_args().raw))
