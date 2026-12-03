# MoonGettext fixtures

All messages and translations here were written for MoonGettext and are licensed under [Apache-2.0](../LICENSE).

The five original PO files cover English, Chinese, French, Russian and Polish. Each contains a UTF-8 message with an emoji, two meanings of “Open”, plain and contextual plurals, and an untranslated key. GNU msgfmt omits that untranslated key from its MO output.

Six further PO fixtures (ar, cs, ja, ko, lt, sl) isolate plain and contextual plural entries. Each rule has 27 boundary samples covering every slot. Arabic translations label the six categories so a wrong index is visible.

Regenerate from the repository root with `python scripts/build_fixtures.py` or pass `--msgfmt PATH`. The committed `mo/<locale>_{le,be,nohash}.mo` were compiled directly by **GNU gettext-tools 1.0**. LE and BE include GNU hash tables. The nohash variant is little-endian.

The two valid `malformed/explicit_empty_{le,be}.mo` files are deliberately built with Python's `struct.pack`. They retain the key `blank` with a zero-length translation and the key `lamp` with an empty middle plural slot. This distinguishes a binary hit on an empty string from the omitted PO key.

## Malformed catalogs (SPEC 4.2)

Run `python scripts/build_fixtures.py --synthetic-only` to reproduce the binary edge cases with the Python standard library. The tests embed the checked-in files directly and exercise `Catalog::from_bytes` and both checked plural queries on each target.

| Input group | Fixture stems |
| --- | --- |
| Short header and bad magic | `empty_file`, `short_header`, `bad_magic` |
| Unsupported revisions | `revision_0_1`, `revision_1_0`, `revision_1_1`, `revision_2_0` |
| Table and descriptor ranges | `count_overflow`, `translation_table_oob`, `hash_table_oob`, `original_end_at_eof`, `original_end_overflow` |
| Termination, order and duplicate keys | `missing_translation_nul`, `unsorted_keys`, `duplicate_keys`, `extra_original_nul` |
| Charset and UTF-8 validation | `charset_*`, `unspecified_nonascii`, `truncated_utf8` |
| Load-time plural errors | `zero_nplurals`, `missing_assignment`, `incomplete_expression`, `nested_65` |
| Query-time plural errors | `division_by_zero`, `modulo_by_zero`, `invalid_index`, `missing_form` |

## SPEC §6.1 coverage

| Dimension | Reproducible check |
| --- | --- |
| Byte order | The catalog tests and golden plan query the same GNU PO in LE, BE and hashless layouts. |
| Query type | `queries_test.mbt` checks four APIs, the same message in different contexts, and misses in both directions. |
| Plural language | `../plural/samples_test.mbt` checks 198 GNUTranslations indices across ten rules. Parser and evaluator tests cover one-form rules, precedence, associativity and short-circuiting. |
| Missing and empty | GNU omits the empty PO entry. The synthetic fixtures retain an empty value and an empty middle slot. Tests check strict hits, source fallbacks and the raw header. |
| Encoding | Eleven locales and the reader tests exercise Unicode, ASCII-only inputs, unsupported charsets and malformed UTF-8. `boundary_test.mbt` checks a catalog over 16 MiB with 4,096 messages, 1,024 emoji per plural slot and a folded CRLF header. |
| Invalid input and numeric boundaries | The malformed suite checks concrete error variants. The large catalog is queried at UInt64 maximum. The adapter suite checks both Int32 extremes and negative template fallback. |
| Targets | Run `moon test --target` with each of `native`, `wasm`, `wasm-gc`. The golden test checks every query value. The target comparison also compares the complete native and wasm-gc output files. |
