"""Capture pre-timing correctness probes from the two release artifacts (bench cwd)."""
import gettext
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def artifact(backend):
    stem = Path("_build") / backend / "release/build/LP-XXX/moonmo/bench/driver/driver"
    if backend == "native":
        return [str(stem.with_suffix(".exe").resolve())]
    return ["moonrun", str(stem.with_suffix(".wasm").resolve()), "--"]


def probe(command):
    run = subprocess.run(command, capture_output=True)
    if run.returncode:
        raise RuntimeError((command, run.returncode, run.stderr.decode("utf-8", "replace")))
    return json.loads(run.stdout) if run.stdout.strip() else None


def main():
    paths = dict(simple="../fixtures/mo/fr_le.mo", complex="../fixtures/mo/pl_le.mo")
    plan = json.loads(Path("queries.json").read_bytes())
    expected = []
    for form, path in paths.items():
        with open(path, "rb") as source:
            catalog = gettext.GNUTranslations(source)
        expected.extend(catalog.gettext(k) for k in plan["plain"])
        expected.extend(catalog.ngettext(plan["singular"], plan["plural"], n)
                        for n in plan[form])
    evidence = {"smoke": [], "clock": {}, "first": []}
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp, "answers.json")
        for backend in ("native", "wasm-gc"):
            cmd = artifact(backend)
            clock = probe(cmd + ["clock"])
            evidence["clock"][backend] = clock
            for lib in ("moonmo", "yan"):
                probe(cmd + ["smoke", lib, *paths.values(), "queries.json", str(out)])
                data = out.read_bytes()
                assert json.loads(data) == expected
                evidence["smoke"].append(dict(lib=lib, backend=backend, exit_code=0,
                                              bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
                out.unlink()
        assert len({row["sha256"] for row in evidence["smoke"]}) == 1
        print("smoke", evidence["smoke"], "clock", evidence["clock"], flush=True)
    for backend, clock in evidence["clock"].items():
        for lib in ("moonmo", "yan"):
            for form, path in paths.items():
                for kind in ("plain", "plural"):
                    readings = [probe(artifact(backend) + ["first", lib, form, path,
                                                          "queries.json", kind]) for _ in range(10)]
                    threshold = max(5000, 5 * clock["min_positive_ns"])
                    count = sum(r["first_ns"] - r["second_ns"] > threshold and
                                r["first_ns"] > 2 * r["second_ns"] for r in readings)
                    evidence["first"].append(dict(backend=backend, lib=lib, catalog=form,
                                                  kind=kind, over_threshold=count, readings=readings))
                    print("first", backend, lib, form, kind, count, "/ 10", flush=True)
    Path("evidence/q1-probes.json").write_text(json.dumps(evidence, indent=2) + "\n",
                                                encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
