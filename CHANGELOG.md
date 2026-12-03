# Changelog

## Unreleased

- Added seeded GNUTranslations differential testing and systematic mutation checks for every MO fixture on native, wasm and wasm-gc.
- Added Arabic, Czech, Japanese, Korean, Lithuanian and Slovenian catalogs in three layouts. The checked-in query plan now covers 65 fixtures and 2,988 rows.
- Measured construction, memory and lookup costs for 100,000 messages. Ordinary lookup now reuses the selected singular translation of a plural entry. [Benchmark](docs/perf.md)
- Documented the public API and added a native lookup command and a standalone Wasm demonstration.

## v0.1.0

| Commits | Delivered |
| --- | --- |
| `fe15f55`, `f98d43d`, `71f656b`, `120584e` | Established the MoonBit project, Apache-2.0 license and three-target CI. Verified the moonpug callback and froze SPEC v1.1. |
| `6527ee3`, `4e91931` | Added original multilingual PO/MO fixtures, three GNU layouts and a review of upstream translation provenance. |
| `ce5198f`, `8c8f2e4`, `649b203` | Implemented revision 0.0 parsing, descriptor and terminator checks, key ordering, strict encoding validation, metadata and binary-search lookups. |
| `55f8b8b`, `348b79a`, `8ca8ff0` | Added the GNU plural lexer, bounded parser and unsigned short-circuit evaluator with four locale sample suites. |
| `816bdd7`, `029afe5` | Connected contextual and plural lookups to Catalog, preserved empty translations and exercised the SPEC error contracts. |
| `355a15e`, `b2014f1` | Isolated file loading and added fixed and switchable moonpug translators. |
| `828bdc5`, `f0b5413`, `ffbe6ec` | Added the Python oracle, cross-target byte comparison, boundary checks and external-catalog verification. |
| `86c1c58`, `8bd37f1`, `a6ba3ef` | Added six-step PowerShell and Bash judging demos, API and defense notes, and clean-clone acceptance. The tagged release passed 70 tests per target and 792 query rows. [Release acceptance](docs/acceptance-v0.1.0.md) |
