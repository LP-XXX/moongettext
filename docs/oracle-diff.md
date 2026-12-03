# GNUTranslations differential report

Run `python scripts/oracle_diff.py --check` from the checkout. The default checks native and wasm-gc; add `--target wasm` to check plain Wasm separately. Without `--check`, the script regenerates [golden.json](../fixtures/oracle/golden.json). The MoonBit test also checks the committed values with no Python process.

Local sample (Windows x64, Python 3.13.5):

```text
113 fixtures, 12074 Oracle rows, 34 SPEC policy rows
native: 12108 rows, 0 diffs
wasm: 12108 rows, 0 diffs
wasm-gc: 12108 rows, 0 diffs
ORACLE DIFF: PASS (0 diffs)
```

The input set contains 81 GNU msgfmt catalogs (27 PO files for 21 languages, each in three layouts), two explicit-empty synthetic catalogs, and 30 defensive fixtures. The common rows exercise load success, the four lookup APIs, raw and structured metadata, missing keys, and empty translations. The original SPEC §6.1 counts remain in place. The first six additions each cover 27 boundary counts. The eight cat PO files each cover 44 counts, contributing 4,560 new Oracle rows across three layouts. The eight book catalogs add another 4,560 rows (570 per language), with 44 counts each including all plural slots. [Fixture and rule provenance](../fixtures/README.md) Every runtime result is computed from the MO bytes. The checker regenerates Python's answers in memory and compares the ordered rows against both the committed golden file and each target's output.

The 34 policy rows cover 26 load-time rejections plus two checked queries for each of four query-time error fixtures. For these rows, `python` records the observed GNUTranslations outcome and `value` records the required MoonGettext outcome. For example, Python loads the unsorted catalog, while MoonGettext must reject it. The missing-form checked query must report `PluralFormOutOfRange`; Python's convenience lookup returns the source plural. The [malformed fixture tests](../fixtures/malformed/malformed_test.mbt) verify the precise error variants and fields.

## Native and wasm-gc byte comparison

Run `python scripts/compare_targets.py`. Each backend writes its own UTF-8 JSON file from the same ordered queries. The script compares the raw files before decoding and reports the first differing byte offset or a length mismatch. The native CI job runs this gate after its Oracle check.

```text
NATIVE == WASM: PASS (0 diffs), 12108 rows, 1171925 bytes
SHA-256 09dc8a1b4ba642fd83837d2ea847502c9f0fe91361b4fcbcd7400c97d70110e0
```

## Seeded catalogs and byte mutations

From the checkout, run both scripts with Python 3 and Moon on PATH. The defaults run native, wasm-gc and wasm. Both commands used seed 20261203 on Windows x64 with Python 3.13.5.

```sh
python scripts/fuzz_catalogs.py --seed 20261203 --catalogs 2000
python scripts/mutate_fixtures.py --per-fixture 1024
```

| Corpus per target | Samples | Result on each of the three targets |
| --- | ---: | --- |
| Random revision-0 catalogs | 2,000 | 74,152 queries matched Python GNUTranslations |
| Random byte mutations, 16 per random catalog | 32,000 | 6,376 accepted and 25,624 typed rejections |
| Distinct mutations per fixture, 113 × 1,024 | 115,712 | 8,399 accepted and 107,313 typed rejections |

The valid random catalogs exercise both byte orders, metadata folding, Unicode, contexts, empty slots and missing keys. Separate seeded streams supply the second four and final eight edits per catalog. The first 1,000 catalogs and their eight prior random edits remain in the corpus. Mutation workers check accepted catalogs against their validated raw entries and compare every frame’s acceptance or concrete rejection diagnostic across targets. Both mutation batches finished with zero panics and identical outcome streams. Python supplies the reference for the valid random catalogs.
