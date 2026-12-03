"""Collect the frozen matrix once, recording timings and the benchmark source revision."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from time import perf_counter, sleep
from pathlib import Path

from runner import BENCH, ROOT, TARGETS, collect, commands, power_scheme


def host_snapshot():
    """One second of system-wide utilization outside any timed process (Windows)."""
    import ctypes
    from ctypes import wintypes

    def ticks():
        fields = [wintypes.FILETIME() for _ in range(3)]
        if not ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in fields)):
            raise ctypes.WinError()
        return [(x.dwHighDateTime << 32) + x.dwLowDateTime for x in fields]

    before = ticks()
    sleep(1)
    after = ticks()
    idle, kernel, user = (b - a for a, b in zip(before, after))
    return {"system_cpu_busy_percent": round(100 * (1 - idle / (kernel + user)), 2),
            "sample_seconds": 1}


def main():
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    expected = "170214dbae0abf600b04350c356b8171c1b7a2cc"
    if source != expected:
        raise ValueError("collect at the frozen Q2 commit; use verify_round7.py rerun for replication")
    subprocess.run(["git", "diff", "--exit-code", expected, "--", "bench/driver", "bench/runner.py",
                    "bench/evidence/calibration.json", "catalog.mbt", "mo", "plural"], cwd=ROOT, check=True)
    directory = BENCH / "results"
    directory.mkdir(exist_ok=True)
    raw = directory / "raw.jsonl"
    meta = directory / "collection.json"
    if raw.exists() or meta.exists():
        raise FileExistsError("formal records already exist")
    binaries = {}
    for target, command in commands(TARGETS).items():
        artifact = Path(command[0] if target == "native" else command[1])
        binaries[target] = hashlib.sha256(artifact.read_bytes()).hexdigest()
    record = dict(host_before=host_snapshot(), driver_commit=source, protocol_version="v3", artifact_sha256=binaries,
                  power_scheme_before=power_scheme(), start_utc=datetime.now(timezone.utc).isoformat())
    started = perf_counter()
    try:
        collect(raw, formal=True)
    finally:
        record.update(wall_s=round(perf_counter() - started, 6),
                      end_utc=datetime.now(timezone.utc).isoformat(),
                      power_scheme_after=power_scheme())
        record["host_after"] = host_snapshot()
        if raw.is_file():
            record["raw_sha256"] = hashlib.sha256(raw.read_bytes()).hexdigest()
        meta.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
