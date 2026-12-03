"""Compare pinned external GNU catalogs without persisting their text."""

import gettext
import hashlib
import json
import struct
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
COUNTS = (0, 1, 2, 5, 12, 22)
TARGETS = ("native", "wasm", "wasm-gc")
MISSING = "__moonmo_polish6_absent__"


def source_keys(data, charset):
    # GNUTranslations has no public key iterator and discards source plurals.
    # Read only the original-string table, in the producer's physical order.
    endian = "<" if data[:4] == b"\xde\x12\x04\x95" else ">"
    _, _, count, originals = struct.unpack_from(endian + "4I", data)
    for index in range(count):
        size, offset = struct.unpack_from(endian + "2I", data, originals + 8 * index)
        if size:
            yield data[offset:offset + size].decode(charset)


def sample(keys):
    groups = {"gettext": [], "ngettext": [], "pgettext": [], "npgettext": []}
    keys = list(keys)
    if any(MISSING in key for key in keys):
        raise ValueError("synthetic miss prefix collides with this catalog")
    for key in keys:
        singular, plural_sep, plural = key.partition("\0")
        context, context_sep, msg = singular.partition("\x04")
        args = [context, msg] if context_sep else [singular]
        method = ("n" if plural_sep else "") + ("p" if context_sep else "") + "gettext"
        groups[method].append(args + ([plural] if plural_sep else []))
    rows = []
    counts = Counter()
    for method, entries in groups.items():
        for args in entries[:1 if method.startswith("n") else 2]:
            numbers = COUNTS if method.startswith("n") else (None,)
            for n in numbers:
                rows.append([method, *args] + ([] if n is None else [n]))
                counts[method] += 1
    for method, args in [
        ("gettext", [MISSING]),
        ("pgettext", [MISSING, MISSING]),
        ("ngettext", [MISSING, MISSING + "s", 1]),
        ("npgettext", [MISSING, MISSING, MISSING + "s", 2]),
    ]:
        rows.append([method, *args])
        counts["missing"] += 1
    return rows, counts


def append_answers(digest, catalog, values):
    for index, value in enumerate(values):
        line = json.dumps([catalog, index, value], separators=(",", ":"), ensure_ascii=False)
        digest.update((line + "\n").encode("utf-8"))


def verify(directory, query, summary_output=None):
    directory = directory.resolve(strict=True)
    repo = HERE.parent
    if directory.is_relative_to(repo):
        raise ValueError("upstream catalog directory must be outside the checkout")
    manifest = json.loads((HERE / "upstream/MANIFEST.json").read_bytes())
    seen = set()
    counts = Counter()
    diffs = dict.fromkeys(TARGETS, 0)
    streams = {key: hashlib.sha256() for key in ("python", *TARGETS)}
    with tempfile.TemporaryDirectory(prefix="moonmo-upstream-queries-") as temp:
        for index, record in enumerate(manifest):
            path = (directory / record["path"]).resolve(strict=True)
            if not path.is_relative_to(directory) or path.is_relative_to(repo) or path in seen:
                raise ValueError(f"invalid or duplicate external catalog at index {index}")
            seen.add(path)
            data = path.read_bytes()
            if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
                raise ValueError(f"source fingerprint mismatch at catalog {index}")
            with path.open("rb") as stream:
                charset = gettext.GNUTranslations(stream).charset() or "ascii"
            rows, categories = sample(source_keys(data, charset))
            expected = query("python", "python", path, rows, Path(temp))
            append_answers(streams["python"], index, expected)
            counts.update(categories)
            for target in TARGETS:
                values = query("moonmo", target, path, rows, Path(temp))
                append_answers(streams[target], index, values)
                diffs[target] += abs(len(expected) - len(values))
                diffs[target] += sum(a != b for a, b in zip(expected, values))
    summary = {
        "rule": "MO original-table order; first two singular and first plural per context category; four synthetic misses per catalog",
        "plural_counts": list(COUNTS),
        "missing_prefix": MISSING,
        "projects": len({record["project"] for record in manifest}),
        "catalogs": len(seen),
        "queries": sum(counts.values()),
        "categories": dict(counts),
        "differences": diffs,
        "output_sha256": {key: digest.hexdigest() for key, digest in streams.items()},
    }
    encoded = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    print(encoded, end="")
    if summary_output:
        destination = summary_output.resolve()
        if destination.is_relative_to(repo):
            raise ValueError("export the redacted summary outside the checkout for review")
        destination.write_text(encoded, encoding="utf-8")
    else:
        if summary != json.loads((HERE / "upstream/SUMMARY.json").read_bytes()):
            raise ValueError("results differ from the pinned redacted summary")
    return int(any(diffs.values()) or summary["projects"] < 2 or len(seen) < 6 or summary["queries"] < 30)
