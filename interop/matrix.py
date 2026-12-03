"""Compile both original catalogs and compare each runtime with their authored answers."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONSUMERS = {
    "moonmo": ("native", "wasm", "wasm-gc"),
    "yan": ("native",),
    "python": ("python",),
}


def gnu_compiler(executable):
    program = str(executable) if executable else shutil.which("msgfmt")
    if not program:
        raise FileNotFoundError("GNU msgfmt missing from PATH. Supply --msgfmt PATH.")
    version = subprocess.check_output([program, "--version"], timeout=15)
    if b"GNU gettext" not in version:
        raise ValueError("Expected GNU gettext-tools in msgfmt --version.")
    print(version.decode("utf-8", errors="replace").splitlines()[0])

    def compile_po(source, output):
        subprocess.run([program, "-o", str(output), str(source)], check=True, timeout=30)

    return compile_po


def run(query_fn, compile_fn, msgfmt=None):
    cases = json.loads((HERE / "queries.json").read_text(encoding="utf-8"))
    if set(cases) != {p.stem for p in (HERE / "po").glob("*.po")}:
        raise ValueError("The query manifest and PO files must cover the same catalogs.")
    total = sum(len(rows) for rows in cases.values())
    methods = {row[0][0] for rows in cases.values() for row in rows}
    if len(cases) < 2 or total < 12 or methods != {"gettext", "pgettext", "ngettext", "npgettext"}:
        raise ValueError("matrix requires two catalogs, twelve queries and all four lookup methods")
    print(f"Original PO: {len(cases)}; queries per runtime: {total}")
    passed_cells = 0
    complete_cells = 0
    with tempfile.TemporaryDirectory(prefix="moonmo-matrix-") as tmp:
        root = Path(tmp)
        for producer in ("GNU", "Yan"):
            compiler = compile_fn
            if producer == "GNU":
                try:
                    compiler = gnu_compiler(msgfmt)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    print(f"{producer} compiler unavailable: {exc}")
                    compiler = None
            outputs = {}
            for name in cases:
                if compiler is None:
                    break
                destination = root / f"{producer}-{name}.mo"
                try:
                    compiler(HERE / "po" / f"{name}.po", destination)
                    if not destination.is_file():
                        raise FileNotFoundError("Compiler returned without producing an MO.")
                    outputs[name] = destination
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                    print(f"{producer} failed to compile {name}: {exc}")

            for consumer, targets in CONSUMERS.items():
                checked = 0
                diffs = 0
                errors = 0
                for target in targets:
                    for name, mo_path in outputs.items():
                        queries, expected = zip(*cases[name])
                        work = root / f"{producer}-{consumer}-{target}-{name}"
                        work.mkdir()
                        try:
                            observed = query_fn(consumer, target, mo_path, list(queries), work)
                        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                            print(f"{producer}/{consumer}/{target}/{name} failed: {exc}")
                            errors += 1
                            continue
                        checked += min(len(expected), len(observed))
                        if len(observed) != len(expected):
                            errors += 1
                            print(f"{producer}/{consumer}/{target}/{name}: "
                                  f"returned {len(observed)} answers for {len(expected)} queries")
                        for index, (want, got) in enumerate(zip(expected, observed)):
                            if type(got) is not str or got != want:
                                diffs += 1
                                print(f"{producer}/{consumer}/{target}/{name}[{index}]: "
                                      f"expected {ascii(want)}, got {ascii(got)}")
                required = total * len(targets)
                complete = checked == required and not errors
                status = "INCOMPLETE" if not complete else "FAIL" if diffs else "PASS"
                complete_cells += int(complete)
                passed_cells += int(complete and diffs == 0)
                print(f"{producer} -> {consumer} ({', '.join(targets)}): {status}; "
                      f"{checked}/{required} answers compared; {diffs} observed differences")
    print(f"Matrix: {complete_cells}/6 complete, {passed_cells}/6 passed")
    return int(passed_cells != 6)
