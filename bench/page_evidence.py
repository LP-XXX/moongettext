"""Run the frozen page through both libraries and retain byte-level evidence."""

from __future__ import annotations

import gettext
import hashlib
import json
import struct
import subprocess
from collections import Counter
from pathlib import Path

BENCH = Path(__file__).resolve().parent
CATALOG = BENCH.parent / "fixtures/mo/fr_le.mo"
TEMPLATE = BENCH / "page/inventory.html"
TEMPLATE_SHA256 = "f9248c506eb198d6fe0bf6c1f1e9675b14cc78a9a8b9daf442c965b6a6bd81dd"
FIELDS = ["type", "msgctxt", "msgid", "count", "answer"]
EXPECTED_CALLS = [
    ("gettext", None, "Ready", None),
    ("pgettext", "menu", "Open", None),
    ("ngettext", None, "lamp", 2),
    ("npgettext", "inventory", "lamp", 2),
    ("npgettext", "shop", "%(count)s item", 2),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def trace_hash(trace):
    """Each non-null field is UTF-8 with a big-endian 32-bit length; FFFFFFFF is null.

    Counts are decimal ASCII. Record boundaries follow the fixed five-field order.
    """
    data = bytearray()
    for record in trace:
        if len(record) != len(FIELDS):
            raise ValueError("unexpected translation trace arity")
        for field in record:
            if field is None:
                data.extend(b"\xff" * 4)
            else:
                encoded = str(field).encode("utf-8")
                data.extend(struct.pack(">I", len(encoded)))
                data.extend(encoded)
    return sha(data)


def option(value):
    """MoonBit core ToJson serializes None as null and Some(x) as [x]."""
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != 1:
        raise ValueError(f"invalid MoonBit Option trace field: {value!r}")
    return value[0]


def decoded_trace(rows):
    return [[kind, option(ctx), key, option(n), option(answer)]
            for kind, ctx, key, n, answer in rows]


def oracle():
    with CATALOG.open("rb") as stream:
        catalog = gettext.GNUTranslations(stream)
    result = []
    for kind, ctxt, msg, n in EXPECTED_CALLS:
        args = ([ctxt] if ctxt else []) + [msg] + ([msg, n] if n is not None else [])
        answer = getattr(catalog, kind)(*args)
        result.append([kind, ctxt, msg, n, None if answer == msg else answer])
    return result


def first_difference(left, right):
    return next((i for i, pair in enumerate(zip(left, right)) if pair[0] != pair[1]),
                None if len(left) == len(right) else min(len(left), len(right)))


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def verify(commands, output_dir, batch_ops):
    """commands maps backend to argv prefix; batch_ops gives pages per batch by backend."""
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    template_hash = sha(TEMPLATE.read_bytes())
    if template_hash != TEMPLATE_SHA256:
        raise ValueError(f"template SHA mismatch: {template_hash}")
    expected = oracle()
    manifest = {
        "page": "inventory.html",
        "source": "repository adapter-test blocks assembled into a new HTML page",
        "template_sha256": template_hash,
        "catalog_sha256": sha(CATALOG.read_bytes()),
        "locale": "fr",
        "context": {"n": 2, "location": "Atelier <Nord> & Est"},
        "trace_fields": FIELDS,
        "trace_encoding": "4-byte unsigned big-endian length + UTF-8, null=FFFFFFFF, count=ASCII decimal",
        "outputs": [],
    }
    reference = None
    problems = []
    for backend, prefix in commands.items():
        for lib in ("moonmo", "yan"):
            name = f"{backend}-{lib}"
            stem = output_dir / name
            ops = batch_ops[backend]
            args = [*prefix, "page", lib, str(CATALOG), str(stem), str(ops)]
            run = subprocess.run(args, cwd=BENCH, capture_output=True)
            row = {"backend": backend, "lib": lib, "exit_code": run.returncode}
            manifest["outputs"].append(row)
            if run.returncode:
                (output_dir / f"{name}.stdout").write_bytes(run.stdout)
                (output_dir / f"{name}.stderr").write_bytes(run.stderr)
                problems.append(f"{name}: driver exit {run.returncode}")
                continue
            data = stem.with_suffix(".html").read_bytes()
            proof = json.loads(stem.with_suffix(".json").read_bytes())
            trace = decoded_trace(proof["trace"])
            calls = proof["batch_callback_counts"]
            hits = sum(r[4] is not None for r in trace)
            changes = sum(r[4] is not None and r[4] != r[2] for r in trace)
            row.update(trace=trace, html_sha256=sha(data), utf8_bytes=len(data), trace_sha256=trace_hash(trace),
                       batch_ops=ops, batch_callback_counts=calls, calls_per_page=len(trace),
                       hits=hits, misses=len(trace) - hits, translated_changes=changes,
                       call_types=dict(Counter(r[0] for r in trace)))
            if reference is None:
                reference = (name, data, trace)
            ref_name, ref_data, ref_trace = reference
            diff = first_difference(ref_data, data)
            query = first_difference(ref_trace, trace)
            if diff is not None or query is not None:
                divergence = {"reference": ref_name, "first_different_byte": diff,
                              "first_different_query_zero_based": query}
                if diff is not None:
                    section = slice(max(0, diff - 12), diff + 16)
                    divergence["bytes_hex"] = [ref_data[section].hex(), data[section].hex()]
                if query is not None:
                    divergence["trace_rows"] = [t[query] if len(t) > query else None
                                                for t in (ref_trace, trace)]
                row["divergence"] = divergence
                problems.append(f"{name}: observed page/trace differs from {ref_name}")
            if calls != [len(expected) * ops] * 4 or proof["batch_ops"] != ops:
                problems.append(f"{name}: warm-up or measured callbacks differ: {calls}")
            if trace != expected or not changes:
                row["expected_trace"] = expected
                problems.append(f"{name}: unexpected lookup trace or no changed translation")
            if b"Atelier &lt;Nord&gt; &amp; Est" not in data:
                problems.append(f"{name}: expected HTML escaping is absent")
    manifest["errors"] = problems
    write_json(output_dir / "page.json", manifest)
    if problems:
        raise ValueError("; ".join(problems))
    return manifest
