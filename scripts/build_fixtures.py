"""Regenerate the committed M1 fixtures (GNU msgfmt with --endianness)."""

import argparse
import struct
import subprocess
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def explicit_empty(endian):
    """A valid MO with entries GNU msgfmt would drop from a PO."""
    entries = [
        (b"", b"Content-Type: text/plain; charset=UTF-8\n"
              b"Plural-Forms: nplurals=3; plural=n%3;\n"),
        (b"blank", b""),
        (b"lamp\0lamps", b"first\0\0third"),
    ]
    count = len(entries)
    first_table = 28
    second_table = first_table + 8 * count
    data_offset = second_table + 8 * count
    header = struct.pack(endian + "7I", 0x950412DE, 0, count, first_table,
                         second_table, 0, 0)
    tables = bytearray()
    data = bytearray()
    for column in zip(*entries):
        for value in column:
            tables.extend(struct.pack(endian + "2I", len(value), data_offset + len(data)))
            data.extend(value + b"\0")
    return header + tables + data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--msgfmt", default="msgfmt", help="path to GNU msgfmt")
    args = parser.parse_args()
    mo = FIXTURES / "mo"
    edge = FIXTURES / "malformed"
    mo.mkdir(exist_ok=True)
    edge.mkdir(exist_ok=True)
    for source in sorted((FIXTURES / "po").glob("*.po")):
        for suffix, options in [
            ("le", ["--endianness=little"]),
            ("be", ["--endianness=big"]),
            ("nohash", ["--endianness=little", "--no-hash"]),
        ]:
            target = mo / f"{source.stem}_{suffix}.mo"
            subprocess.run([args.msgfmt, *options, "-o", target, source], check=True)
    for suffix, endian in [("le", "<"), ("be", ">")]:
        (edge / f"explicit_empty_{suffix}.mo").write_bytes(explicit_empty(endian))


if __name__ == "__main__":
    main()
