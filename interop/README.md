# gettext interoperability

The judge entry in the root README uses only the root workspace. This optional module compares actual MO output from GNU msgfmt and YanFangNie/moongettext 0.1.1. Its Moon bridge calls the published compiler and runtime APIs. The latter package's release ZIP has SHA-256 `437289439235baac1f3fc8f540add7dd8f76ea5b4907b1ebe7d482831886d338`.

Run from the repository root with Python 3.9+, Moon and GNU msgfmt available. The verifier checks the JSON manifest against the modern Moon manifest, copies the bridge into a temporary workspace, and resolves the root library by local path. Moon 0.1.20261126 requires the modern manifest. The registry dependency and its bundled examples stay outside the repository. For an offline run, populate the Moon package cache beforehand.

```text
python "interop/verify_interop.py" matrix
python "interop/verify_interop.py" matrix --msgfmt "<path-to-GNU-msgfmt>"
python "interop/verify_interop.py" upstream --upstream-dir "<external-catalog-directory>"
```

The bridge represents each query as a JSON array beginning with its public method name, followed by positional arguments. Each result is a UTF-8 JSON string in the same position. Both runtimes accept the tested nonnegative counts within signed 32-bit range. The bridge calls `parse_po` and `compile_mo_checked` for the Yan producer, and loads the same bytes into each requested consumer. Original test data is licensed under the repository's Apache-2.0 license.

## Measured matrix

Two original PO files contribute 19 queries (12 Chinese, seven Polish). Rows count individual returned strings checked against the authored answers. The moonmo column covers native, wasm and wasm-gc, with 19 answers each.

| Producer | moonmo | Yan native | Python GNUTranslations |
| --- | --- | --- | --- |
| GNU gettext-tools 1.0 | 57/57 | 19/19 | 19/19 |
| Yan 0.1.1 | 57/57 | 19/19 | 19/19 |

All six cells passed, with zero differing strings. The Chinese empty PO translation exercises the compiled catalogs' public fallback. Explicit empty MO slots have separate root policy tests.

## Real upstream catalogs

Extract each named MO from the distribution and internal path in [the source manifest](upstream/MANIFEST.json), placing it under the external directory at the record's `path`. The verifier checks its byte length and SHA-256 before sampling. Sources were screened and verified in 152.584 seconds.

Sphinx 8.2.3 (ja/fr/pl), Spyder 6.0.7 (de/zh_CN) and Django 5.2.8 (de/ru) supplied seven catalogs. In MO original-table order the sampler takes the first two available singular entries and the first available plural entry, separately for plain and contextual keys. Counts for each plural are 0, 1, 2, 5, 12 and 22. Four synthetic misses per catalog cover all methods. The 76 queries comprise 14 plain singular hits, 30 plain plural hits, four contextual singular hits and 28 misses. The selected catalogs yielded no contextual plural hit. The original matrix exercises that case.

Each target matched Python on all 76 strings. The [redacted result](upstream/SUMMARY.json) pins query counts and an ordered SHA-256 digest per runtime, computed over UTF-8 JSON lines containing catalog ordinal, query ordinal and answer. Original keys, translations, query plans and MO files stay outside the checkout. The upstream command verifies the pinned summary on each run.
