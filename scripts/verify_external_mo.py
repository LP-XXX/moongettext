"""Compare a locally supplied MO (or compile a PO and compare it) with the current MoonGettext core, in temp files."""

import argparse
import gettext
import json
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

COUNTS = (0, 1, 2, 4, 5, 11, 12, 14, 21, 22, 101, 112)

TEST = r'''
#derive(FromJson)
priv struct Answer {
  raw : String
  ordinary : String
  context : String?
  msg : String
  samples : Array[(UInt, String)]
}

test "every compiled entry matches GNUTranslations" {
  let expected : Map[String, Answer] = @json.from_json(@json.parse(@utf8.decode(answers[:])))
  let catalog = @lib.Catalog::from_bytes(binary)
  let parsed = @mo.parse_mo(binary)
  assert_eq(parsed.entries.length(), expected.length())
  for index, entry in parsed.entries {
    let key = @utf8.decode(entry.key_bytes[:])
    guard expected.get(key) is Some(pair) else {
      fail("Unexpected entry at index \{index}")
    }
    assert_true(@utf8.decode(entry.trans_bytes[:]) == pair.raw,
      msg="Translation slots differ at index \{index}")
    let ordinary = match pair.context {
      Some(ctx) => catalog.pgettext(ctx, pair.msg)
      None => catalog.gettext(pair.msg)
    }
    assert_true(ordinary == pair.ordinary,
      msg="Catalog lookup differs at index \{index}")
    for (n, want) in pair.samples {
      let got = match pair.context {
        Some(ctx) => catalog.npgettext(ctx, pair.msg, "fallback", n.to_uint64())
        None => catalog.ngettext(pair.msg, "fallback", n.to_uint64())
      }
      assert_true(got == want, msg="Plural lookup differs at index \{index}, n=\{n}")
    }
  }
}
'''


def oracle_answers(binary):
    """GNUTranslations exposes no public key iterator. Preserve every plural slot."""
    with binary.open("rb") as stream:
        oracle = gettext.GNUTranslations(stream)
    answers = {}
    plurals = {}
    for key, value in oracle._catalog.items():
        if isinstance(key, tuple):
            singular, slot = key
            plurals.setdefault(singular, {})[slot] = value
        else:
            answers[key] = value
    for key, slots in plurals.items():
        answers[key] = "\0".join(slots[i] for i in range(len(slots)))

    result = {}
    for key, raw in answers.items():
        context, separator, msg = key.partition("\x04")
        if separator:
            ordinary = oracle.pgettext(context, msg)
            samples = [(n, oracle.npgettext(context, msg, "fallback", n))
                       for n in COUNTS] if key in plurals else []
        else:
            context, msg = None, key
            ordinary = oracle.gettext(msg)
            samples = [(n, oracle.ngettext(msg, "fallback", n))
                       for n in COUNTS] if key in plurals else []
        result[key] = dict(raw=raw, ordinary=ordinary, msg=msg, samples=samples)
        if context is not None:
            result[key]["context"] = context
    return result


def verify(binary, workspace):
    probe = workspace / "probe"
    probe.mkdir()
    expected = oracle_answers(binary)
    answers = workspace / "answers.json"
    answers.write_text(json.dumps(expected, ensure_ascii=True), encoding="utf-8")

    # Resolve the library directly from this checkout, keeping assets and builds
    # under the temporary workspace even when the caller runs elsewhere.
    members = [ROOT.as_posix(), "probe"]
    (workspace / "moon.work").write_text("members = " + json.dumps(members), encoding="utf-8")
    (probe / "moon.mod").write_text(
        'name = "local/external_check"\nversion = "0.0.0"\nimport { "moongettext@0.1.0" }\n',
        encoding="utf-8",
    )
    (probe / "moon.pkg").write_text(
        'import { "moongettext" @lib, "moongettext/mo", '
        '"moonbitlang/core/encoding/utf8", "moonbitlang/core/json" } for "wbtest"\n',
        encoding="utf-8",
    )
    for path, name in [(binary, "binary"), (answers, "answers")]:
        subprocess.run(["moon", "tool", "embed", "--binary", "--input", path,
                        "--output", probe / f"{name}_wbtest.mbt", "--name", name], check=True)
    (probe / "verify_wbtest.mbt").write_text(TEST, encoding="utf-8")
    subprocess.run(["moon", "test", "--target", "native", "probe"], cwd=workspace, check=True)
    samples = sum(len(row["samples"]) for row in expected.values())
    print(f"PASS: {len(expected)} compiled entries, {samples} plural queries compared with GNUTranslations")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--mo", type=Path, help="path to a compiled MO (no msgfmt needed)")
    group.add_argument("--po", type=Path, help="path to a local PO")
    parser.add_argument("--msgfmt", default="msgfmt", help="path to GNU msgfmt")
    args = parser.parse_args()
    source = (args.mo or args.po).resolve()
    if not source.is_file():
        parser.error("the supplied path is not a file")
    try:
        with tempfile.TemporaryDirectory(prefix="moongettext-external-") as temp:
            binary = source
            if args.po:
                binary = Path(temp) / "external.mo"
                subprocess.run([args.msgfmt, "-o", binary, source], check=True)
            verify(binary, Path(temp))
    except (OSError, ValueError, LookupError, struct.error, subprocess.CalledProcessError) as error:
        parser.exit(1, f"External verification failed: {error}\n")


if __name__ == "__main__":
    main()

