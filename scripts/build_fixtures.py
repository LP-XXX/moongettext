"""Regenerate the GNU msgfmt catalogs and deterministic synthetic MO cases."""

import argparse
import struct
import subprocess
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def image(entries, endian="<"):
    """Pack the supplied rows in order; lengths exclude the trailing NUL."""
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


def explicit_empty(endian):
    return image([
        (b"", b"Content-Type: text/plain; charset=UTF-8\n"
              b"Plural-Forms: nplurals=3; plural=n%3;\n"),
        (b"blank", b""),
        (b"lamp\0lamps", b"first\0\0third"),
    ], endian)


def with_word(data, offset, value):
    return data[:offset] + struct.pack("<I", value) + data[offset + 4:]


def rule_image(field):
    return image([
        (b"", b"Plural-Forms: " + field + b"\n"),
        (b"ctx\x04lamp\0lamps", b"one\0many"),
        (b"lamp\0lamps", b"one\0many"),
    ])


def malformed_images():
    # One ASCII row: header [0,28), descriptors [28,44), payload [44,48).
    base = image([(b"k", b"v")])
    yield "empty_file", b""
    yield "short_header", base[:27]
    yield "bad_magic", with_word(base, 0, 0)
    for major, minor in [(0, 1), (1, 0), (1, 1), (2, 0)]:
        yield f"revision_{major}_{minor}", with_word(base, 4, major << 16 | minor)
    yield "count_overflow", with_word(base, 8, 0xffffffff)
    yield "translation_table_oob", with_word(base, 16, len(base))
    yield "hash_table_oob", with_word(with_word(base, 20, 1), 24, len(base))
    yield "original_end_at_eof", with_word(base, 28, 4)
    yield "original_end_overflow", with_word(with_word(base, 28, 2), 32, 0xffffffff)
    yield "missing_translation_nul", base[:-1] + b"x"
    yield "unsorted_keys", image([(b"z", b"z"), (b"a", b"a")])
    yield "duplicate_keys", image([(b"x", b"x"), (b"x\0xs", b"x\0xs")])
    yield "extra_original_nul", image([(b"x\0xs\0x", b"x")])
    for label in ["ISO-8859-1", "GBK", "CHARSET", "UTF-16"]:
        header = b"Content-Type: text/plain; charset=" + label.encode() + b"\n"
        yield "charset_" + label.lower().replace("-", "_"), image([(b"", header)])
    yield "unspecified_nonascii", image([(b"k", b"\xc3\xa9")])
    utf8 = (b"", b"Content-Type: text/plain; charset=UTF-8\n")
    yield "truncated_utf8", image([utf8, (b"k", b"v\xf0\x9f\x8f")])
    yield "zero_nplurals", rule_image(b"nplurals=0; plural=0;")
    yield "missing_assignment", rule_image(b"nplurals=2")
    yield "incomplete_expression", rule_image(b"nplurals=2; plural=n+;")
    yield "nested_65", rule_image(b"nplurals=2; plural=" + b"(" * 65 + b"n" + b")" * 65)
    yield "division_by_zero", rule_image(b"nplurals=2; plural=n/0;")
    yield "modulo_by_zero", rule_image(b"nplurals=2; plural=n%(n-n);")
    yield "invalid_index", rule_image(b"nplurals=2; plural=n;")
    yield "missing_form", rule_image(b"nplurals=3; plural=n%3;")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--msgfmt", default="msgfmt", help="path to GNU msgfmt")
    parser.add_argument("--synthetic-only", action="store_true",
                        help="regenerate the struct-packed fixtures without msgfmt")
    args = parser.parse_args()
    mo = FIXTURES / "mo"
    edge = FIXTURES / "malformed"
    mo.mkdir(exist_ok=True)
    edge.mkdir(exist_ok=True)
    if not args.synthetic_only:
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
    for name, data in malformed_images():
        (edge / f"{name}.mo").write_bytes(data)


if __name__ == "__main__":
    main()
