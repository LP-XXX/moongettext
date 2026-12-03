"""Measure release-native Catalog with a temporary 100,000-message MO. Requires psutil."""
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


def measure(executable, path):
    with subprocess.Popen([executable, path], stdout=subprocess.PIPE, text=True) as child:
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


def main():
    build = subprocess.run(["moon", "build", "--target", "native", "--release",
                            "--output-json", "fs/benchmark"], cwd=ROOT,
                           stdout=subprocess.PIPE, text=True, check=True)
    executable = json.loads(build.stdout)["path"]
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "benchmark.mo"
        path.write_bytes(catalog())
        print(f"{path.stat().st_size} input bytes; ns/lookup, ms/build, peak MiB")
        runs = [measure(executable, path) for _ in range(7)]
        for r in runs:
            print(r)
        print("medians", {k: statistics.median(r[k] for r in runs) for k in runs[0]})


if __name__ == "__main__":
    main()
