"""Measure a release Catalog worker with a temporary 100,000-message MO. Requires psutil."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

import psutil

from build_fixtures import image
from oracle_diff import ROOT


def catalog():
    header = (b"Plural-Forms: nplurals=3; plural=(n%10==1 && n%100!=11 ? 0 : "
              b"n%10>=2 && n%10<=4 && (n%100<12 || n%100>14) ? 1 : 2);\n")
    rows = [(b"", header)]
    rows.extend((f"ordinary-{i}".encode(), b"value") for i in range(100000, 150000))
    rows.extend((f"plural-{i}\0plural-{i}s".encode(), b"one\0some\0many")
                for i in range(100000, 150000))
    return image(rows)


def measure(command, path):
    with subprocess.Popen([*command, path], stdout=subprocess.PIPE, text=True) as child:
        proc = psutil.Process(child.pid)
        peak = 0
        while child.poll() is None:
            try:
                mem = proc.memory_info()
            except psutil.NoSuchProcess:
                break
            peak = max(peak, getattr(mem, "peak_wset", mem.rss))
            time.sleep(0.002)
        output = child.communicate()[0]
        if child.returncode:
            raise RuntimeError(f"benchmark exited with {child.returncode}")
    results = {key: float(value) for key, value in (line.split() for line in output.splitlines())}
    results["peak_MiB"] = peak / 2 ** 20
    return results


def worker(target):
    build = subprocess.run(["moon", "build", "--target", target, "--release",
                            "--output-json", "fs/benchmark"], cwd=ROOT,
                           stdout=subprocess.PIPE, text=True, check=True)
    artifact = json.loads(build.stdout)["path"]
    return [artifact] if target == "native" else ["moonrun", artifact]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("native", "wasm", "wasm-gc"), action="append",
                        help="repeat to interleave targets; default: native")
    parser.add_argument("--runs", type=int, default=7, help="fresh processes per target")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    targets = list(dict.fromkeys(args.target or ["native"]))
    commands = {t: worker(t) for t in targets}
    samples = {t: [] for t in targets}
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "benchmark.mo"
        path.write_bytes(catalog())
        print(f"{path.stat().st_size} input bytes; ns/lookup, ms/build, peak MiB")
        for i in range(args.runs):
            for target in targets if i % 2 == 0 else reversed(targets):
                result = measure(commands[target], path)
                samples[target].append(result)
                print(target, i + 1, result, flush=True)
        for target, runs in samples.items():
            print(target, "medians", {k: statistics.median(r[k] for r in runs) for k in runs[0]})


if __name__ == "__main__":
    main()
