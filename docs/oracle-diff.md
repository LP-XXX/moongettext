# GNUTranslations differential report

Run `python scripts/oracle_diff.py --check` from the checkout. The default checks native and wasm-gc; add `--target wasm` to check plain Wasm separately. Without `--check`, the script regenerates [golden.json](../fixtures/oracle/golden.json). The MoonBit test also checks the committed values with no Python process.

Local sample (Windows x64, Python 3.13.5):

```text
89 fixtures, 7514 Oracle rows, 34 SPEC policy rows
native: 7548 rows, 0 diffs
wasm: 7548 rows, 0 diffs
wasm-gc: 7548 rows, 0 diffs
ORACLE DIFF: PASS (0 diffs)
```

The input set contains 57 GNU msgfmt catalogs (19 PO files for 17 languages, each in three layouts), two explicit-empty synthetic catalogs, and 30 defensive fixtures. The common rows exercise load success, the four lookup APIs, raw and structured metadata, missing keys, and empty translations. The original SPEC §6.1 counts remain in place. The first six additions each cover 27 boundary counts. The next eight PO files each cover 44 counts, contributing 4,560 new Oracle rows across three layouts. [Fixture and rule provenance](../fixtures/README.md) Every runtime result is computed from the MO bytes. The checker regenerates Python's answers in memory and compares the ordered rows against both the committed golden file and each target's output.

The 34 policy rows cover 26 load-time rejections plus two checked queries for each of four query-time error fixtures. For these rows, `python` records the observed GNUTranslations outcome and `value` records the required MoonGettext outcome. For example, Python loads the unsorted catalog, while MoonGettext must reject it. The missing-form checked query must report `PluralFormOutOfRange`; Python's convenience lookup returns the source plural. The [malformed fixture tests](../fixtures/malformed/malformed_test.mbt) verify the precise error variants and fields.

## Native and wasm-gc byte comparison

Run `python scripts/compare_targets.py`. Each backend writes its own UTF-8 JSON file from the same ordered queries. The script compares the raw files before decoding and reports the first differing byte offset or a length mismatch. The native CI job runs this gate after its Oracle check.

```text
NATIVE == WASM: PASS (0 diffs), 7548 rows, 729021 bytes
SHA-256 6f8cbdfa2640d2df9213affd48067e1b545ffefb1d9bd3d5ac898d32292d3717
```
