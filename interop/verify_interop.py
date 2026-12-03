"""Run independent gettext interoperability checks without installing in the checkout."""

import argparse
import gettext
import json
import shutil
import subprocess
import sys
import tempfile
from functools import partial
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def bridge(workspace, target, *args):
    subprocess.run(
        ["moon", "run", "--target", target, "bridge", "--", *args],
        cwd=workspace, check=True,
    )


def compile_yan(workspace, po_path, mo_path):
    bridge(workspace, "native", "compile", po_path.resolve(), mo_path.resolve())


def query(workspace, consumer, target, mo_path, queries, temp_path):
    if consumer == "python":
        with mo_path.open("rb") as stream:
            catalog = gettext.GNUTranslations(stream)
        return [getattr(catalog, method)(*args) for method, *args in queries]
    with tempfile.TemporaryDirectory(dir=temp_path) as directory:
        plan = Path(directory, "queries.json")
        answers = Path(directory, "answers.json")
        plan.write_text(json.dumps(queries, ensure_ascii=False), encoding="utf-8")
        bridge(workspace, target, consumer, mo_path.resolve(), plan.resolve(), answers.resolve())
        values = json.loads(answers.read_bytes())
        if not isinstance(values, list) or not all(isinstance(s, str) for s in values):
            raise ValueError("bridge output must be a JSON array of strings")
        return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    matrix = modes.add_parser("matrix")
    matrix.add_argument("--msgfmt", help="path to GNU msgfmt")
    upstream = modes.add_parser("upstream")
    upstream.add_argument("--upstream-dir", required=True, type=Path)
    upstream.add_argument("--summary-output", type=Path, help="export a new redacted summary outside the repository")
    args = parser.parse_args()
    # The dependency archive includes a third-party example PO. Keep the entire
    # dependency installation, query plans and answer files outside this checkout.
    with tempfile.TemporaryDirectory(prefix="moonmo-interop-") as directory:
        workspace = Path(directory).resolve()
        if workspace.is_relative_to(HERE.parent):
            raise ValueError("select a system temp directory outside the checkout")
        manifest = json.loads((HERE / "moon.mod.json").read_bytes())
        fields = [f"{key} = {json.dumps(manifest[key])}" for key in ("name", "version", "license")]
        deps = [f'  "{name}@{version}",' for name, version in manifest["deps"].items()]
        expected = "\n\n".join(fields + ["import {\n" + "\n".join(deps) + "\n}"]) + "\n"
        if (HERE / "moon.mod").read_text(encoding="utf-8") != expected:
            raise ValueError("interop module declarations disagree")
        (workspace / "moon.mod").write_text(expected, encoding="utf-8")
        shutil.copytree(HERE / "bridge", workspace / "bridge")
        members = [".", HERE.parent.as_posix()]
        (workspace / "moon.work").write_text("members = " + json.dumps(members), encoding="utf-8")
        lookup = partial(query, workspace)
        if args.mode == "matrix":
            from matrix import run
            return run(lookup, partial(compile_yan, workspace), msgfmt=args.msgfmt)
        from upstream_check import verify
        return verify(args.upstream_dir, lookup, args.summary_output)


if __name__ == "__main__":
    raise SystemExit(main())
