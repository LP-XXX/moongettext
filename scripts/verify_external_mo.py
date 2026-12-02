"""Compare a locally supplied PO with the current MoonGettext core, in temp files."""

import argparse
import gettext
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TEST = r'''
test "every compiled entry matches GNUTranslations" {
  let expected : Map[String, Array[String]] = @json.from_json(@json.parse(answers))
  let catalog = @lib.Catalog::from_bytes(binary)
  let parsed = @mo.parse_mo(binary)
  assert_eq(parsed.entries.length(), expected.length())
  for index, entry in parsed.entries {
    let key = @utf8.decode(entry.key_bytes[:])
    guard expected.get(key) is Some(pair) else {
      fail("Unexpected entry at index \{index}")
    }
    assert_true(@utf8.decode(entry.trans_bytes[:]) == pair[0],
      msg="Translation slots differ at index \{index}")
    assert_true(catalog.try_gettext(key) == Some(pair[1]) && catalog.gettext(key) == pair[1],
      msg="Catalog lookup differs at index \{index}")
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
            answers[key] = [value, oracle.gettext(key)]
    for key, slots in plurals.items():
        raw = "\0".join(slots[i] for i in range(len(slots)))
        answers[key] = [raw, oracle.gettext(key)]
    return answers


def verify(po, msgfmt, workspace):
    probe = workspace / "probe"
    probe.mkdir()
    binary = workspace / "external.mo"
    subprocess.run([msgfmt, "-o", binary, po], check=True)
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
        '"moonbitlang/core/encoding/utf8", "moonbitlang/core/json" }\n',
        encoding="utf-8",
    )
    for path, mode, name in [(binary, "--binary", "binary"), (answers, "--text", "answers")]:
        subprocess.run(["moon", "tool", "embed", mode, "--input", path,
                        "--output", probe / f"{name}.mbt", "--name", name], check=True)
    (probe / "verify_wbtest.mbt").write_text(TEST, encoding="utf-8")
    subprocess.run(["moon", "test", "--target", "native", "probe"], cwd=workspace, check=True)
    print(f"PASS: {len(expected)} compiled entries compared with GNUTranslations")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--po", required=True, type=Path, help="path to a local PO")
    parser.add_argument("--msgfmt", default="msgfmt", help="path to GNU msgfmt")
    args = parser.parse_args()
    if not args.po.is_file():
        parser.error("the supplied PO path is not a file")
    try:
        with tempfile.TemporaryDirectory(prefix="moongettext-external-") as temp:
            verify(args.po.resolve(), args.msgfmt, Path(temp))
    except (OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"External verification failed: {error}\n")


if __name__ == "__main__":
    main()

