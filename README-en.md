# MoonGettext

[中文版](README.md)

MoonGettext is a pure MoonBit GNU gettext runtime. Give it the bytes of a compiled MO catalog to look up ordinary, contextual and plural messages on Native or Wasm. The core uses only the MoonBit standard library. Separate packages handle file loading and connect catalogs to moonpug.

## Five-minute acceptance check

Run these commands from the repository root. The first command clones the current local commits into a new sibling directory. Choose a destination that does not already exist. The commands work in PowerShell and Bash.

```sh
git clone . ../moongettext-polish4-check
cd ../moongettext-polish4-check
moon test --target native
moon test --target wasm
moon test --target wasm-gc
moon run --target wasm-gc examples/todo
```

Each target should report `Total tests: 105, passed: 105, failed: 0.` The checklist shows `2 tasks left`, `剩余 2 项任务` and `2 tâches restantes`. You need Git, MoonBit and a C toolchain for Native. When resolving workspace dependencies for the first time, Moon needs registry access or a populated package cache.

### Six-step verification script

Check that `moon version --all` works. The local acceptance run used `moon 0.1.20261126`. From the repository root, run the script for your shell. Moon resolves moonpug and the file adapter's dependencies from the workspace manifests. [Install MoonBit](https://www.moonbitlang.com/download/)

**Windows PowerShell**

```powershell
.\scripts\verify_all.ps1
```

**Bash on Linux or macOS, or Git Bash on Windows**

```bash
bash scripts/verify_all.sh
```

| Step | What to look for |
| --- | --- |
| 1 | Byte order, revision, entry count, charset and plural formula for both French MO layouts |
| 2 | The translation of `Ready`, two meanings of `Open`, a missing key and an explicitly empty translation |
| 3 | English, French, Russian and Polish plural indices and translations. Compare French at 0 and Russian and Polish at 21 |
| 4 | The same compiled template rendered in English and then Russian |
| 5 | Native and wasm-gc write their full query streams to separate files for a byte comparison |
| 6 | Three target test suites check the committed golden data. With Python 3 available, the script also runs a live comparison |

The last line begins with `SUMMARY: 6/6 steps PASS` on success. Without Python it includes `live Oracle: SKIP`. Steps 1–6 use committed MO files and golden data. Both scripts have been exercised on Windows with a normal PATH and with Python and msgfmt hidden.

## Documentation

Project guides are in Chinese. [Tutorial](docs/tutorial.md) · [API reference](docs/api.md) · [Contributing](CONTRIBUTING.md) · [Frozen specification](SPEC.md)

## Quick start and API

Follow a two-message catalog through loading, plural queries, language switching and fallback. [Step-by-step tutorial (Chinese)](docs/tutorial.md)

Run `moon run --target wasm-gc examples/demo` for the demonstration. To use the core from your own package, include this repository's root module in your Moon workspace. Add `import { "moongettext@0.1.0" }` to the caller's `moon.mod` and `import { "moongettext" }` to its `moon.pkg`. This function takes the bytes of a French catalog.

```moonbit
fn menu_label(bytes : Bytes) -> String raise @moongettext.GettextError {
  let cat = @moongettext.Catalog::from_bytes(bytes)
  cat.pgettext("menu", "Open")
}
```

With `fixtures/mo/fr_le.mo` the result is `Ouvrir la carte`. On a target with filesystem access, `moongettext/fs` also provides `load_catalog_from_file(path)`. The Wasm demo embeds its MO bytes at build time. [Demo source](examples/demo/main.mbt)

| API | Behavior |
| --- | --- |
| `Catalog::from_bytes` / `Catalog::empty` | Build a read-only MO catalog or start with an empty catalog for source fallback |
| `gettext` / `pgettext` | Look up a message ID, optionally in context. Missing keys return the source text |
| `ngettext` / `npgettext` | Supply singular and plural source text and a `UInt64` count. The contextual method also takes a context |
| `try_gettext` / `try_pgettext` | Return `String?` so callers can distinguish missing keys from empty translations |
| `try_ngettext_checked` / `try_npgettext_checked` | Supply a singular key, count and optional context. Evaluation errors and unavailable slots raise specific errors |
| `metadata()` / `plural_rule()` / `len()` | Inspect headers, the compiled rule or the entry count, which includes a stored metadata header |
| `mo.parse_mo` / `plural.parse_expr` / `PluralRule::parse` | Inspect the binary layout, parse an expression or parse a complete plural declaration |
| `make_translator` / `make_switchable_translator` | Connect a fixed catalog or a switchable catalog reference to moonpug's `translate` callback |

### Trilingual checklist

Display the same tasks in English, Chinese and French. The title and remaining count come from three embedded GNU catalogs. Task names retain the text the user entered.

```sh
moon run --target wasm-gc examples/todo
```

Choose `en`, `zh` or `fr` to supply your own tasks. Tasks after `--done` are complete. A language argument alone produces an empty list. The following command shows one open task and one completed task, ending with `1 tâche restante`.

```sh
moon run --target native examples/todo -- fr "Relire le texte" --done "Créer le fichier"
```

The same arguments work on `native`, `wasm` and `wasm-gc`. After editing a translation, regenerate its MO from the repository root, for example with `msgfmt --endianness=little -o examples/todo/locale/fr.mo examples/todo/locale/fr.po`. [Checklist source](examples/todo/main.mbt)

### Trilingual football scoreboard

Display a 2–1 match in English, French and Czech, including goal counts and the result. Append `-- cs home away away` to score your own match. Each team name records one goal for that team. A language argument alone starts at 0–0. [Scoreboard source](examples/scoreboard/main.mbt)

```sh
moon run --target wasm-gc examples/scoreboard
```

### Trilingual duration converter

Convert minutes into hours and remaining minutes. The default displays 125 minutes in English, Chinese and French, selecting a plural form independently for each unit. Append `-- fr 61` to print `Durée · 1 heure · 1 minute`. Choose `en`, `zh` or `fr` and a nonnegative decimal minute count up to the UInt64 maximum. The same arguments work on all three targets. [Converter source](examples/duration/main.mbt)

```sh
moon run --target wasm-gc examples/duration
```

### Lookup and Wasm examples

The lookup tool writes the translation or source fallback to standard output. Its exit code is 2 for invalid arguments and 1 for file or catalog errors.

```sh
moon run --target native examples/lookup -- fixtures/mo/fr_le.mo Open --context menu
moon run --target wasm examples/wasm
moon run --target wasm-gc examples/wasm
```

The first command prints `Ouvrir la carte`. The Wasm examples embed a big-endian Arabic catalog and show all six plural slots for counts 0, 1, 2, 3, 11 and 100.

## Architecture

Arrows point from caller to dependency. The file and template adapters use the root package. The binary reader and plural engine are independent of each other.

```mermaid
flowchart LR
    accTitle: MoonGettext package dependencies
    accDescr: File and template adapters use Catalog, which uses the binary reader and the plural engine.
    fs["fs · files to Bytes"] --> catalog
    pug["adapters/moonpug · translation callback"] --> catalog
    demo["examples/demo · embedded MO"] --> catalog
    demo --> pug
    catalog["Catalog · lookup and fallback"] --> mo["mo · validation and metadata"]
    catalog --> plural["plural · lexer, parser and evaluation"]
```

## Test matrix and results

| SPEC §6.1 | Coverage |
| --- | --- |
| Byte order | 29 languages, 36 PO files, each tested in LE, BE and hashless layouts |
| Queries | All four APIs, context isolation and singular lookup of plural entries |
| Plural rules | The en/fr/ru/pl reference counts, 27 counts each for ar/cs/ja/ko/lt/sl, 44 each for the Russian, Ukrainian, Polish, Irish, Welsh, Maltese, Icelandic and Macedonian cat fixtures, and 44 each for the ar/lt/lv/ro/cs/sk/sl/hr book fixtures. The nine day fixtures cover at least 44 counts each, with additional million-boundary checks for Breton, Spanish, Italian and Portuguese. Tests also cover precedence, right-associative conditionals and short-circuiting |
| Missing and empty | Keys omitted by GNU msgfmt, explicit empty values and plural slots, metadata and source fallback |
| Encoding | Multilingual UTF-8, undeclared ASCII and invalid UTF-8. A catalog over 16 MiB contains 4,096 messages with 1,024 lantern emoji per plural slot |
| Errors and boundaries | Typed header, offset, terminator, ordering, charset, rule and slot errors. Folded metadata, UInt64 maximum and signed adapter count limits |
| Target parity | native, wasm and wasm-gc pass 105/105 tests each. Native and wasm-gc produce identical 1,752,624-byte JSON files |

The live differential suite covers 140 fixtures and 17,646 rows per target. Python supplies 17,612 expected results and the SPEC defines 34 strict policy results. All three targets had zero differences. MoonBit tests also check all 17,646 committed rows. [Fixture matrix](fixtures/README.md) · [Differential report](docs/oracle-diff.md)

Seed `20261203` generates 3,000 random catalogs with 111,772 Python comparisons per target. Each target also processes 96,000 random mutations and 286,720 mutations of committed fixtures. The checks cover loading, rejection diagnostics and queries on accepted inputs. Reproduce with `python scripts/fuzz_catalogs.py` and `python scripts/mutate_fixtures.py`.

## Performance

Eight fresh processes per backend loaded the same 100,000-message MO. Median construction took **143.11 ms on native, 133.86 ms on wasm and 89.23 ms on wasm-gc**. Median singular-key lookup took **1,039.48, 869.96 and 812.14 ns/query**, respectively, over 200,000 lookups per process. [Host, timing boundaries and reproduction command](docs/perf.md)

## GNU and Python semantics

GNU msgfmt omits untranslated PO entries. If the MO explicitly stores an empty translation, `try_gettext` returns `Some("")` and the convenience API returns an empty string. Missing entries and plural evaluation errors in convenience queries trigger source fallback. Source plurals select the singular only at `n == 1`. Use `metadata()` for structured headers and the empty message ID for the raw header.

Ordinary lookup of a plural entry uses Python's `plural(1)` slot. GNU libintl uses slot 0, so a custom rule can produce different answers. MoonGettext tries slot 0 when its selected index is invalid or missing. Loading accepts revision 0.0 with UTF-8 or undeclared 7-bit ASCII. Lookup uses the sorted original table. If a hash table is present, the loader checks its bounds. [Frozen SPEC](SPEC.md) · [Design notes](docs/defense-notes.md)

To check a local catalog, run `python scripts/verify_external_mo.py --mo /path/to/catalog.mo`. For PO input, use `--po /path/to/catalog.po` and optionally `--msgfmt` to locate the GNU tool. The script compares entries in a temporary directory. External assets stay on your machine.

## License and references

The code and original PO/MO fixtures use Apache-2.0. Upstream documentation prose has licenses that vary by source and date. The project distributes its own translations. The provenance record lists upstream versions, paths and licensing decisions. [LICENSE](LICENSE) · [Third-party provenance](THIRD_PARTY_NOTICES.md)

The binary format, plural expressions and reference lookup behavior follow the GNU gettext manual and Python's standard library. The moonpug integration is exercised by rendering tests. [GNU MO format](https://www.gnu.org/software/gettext/manual/html_node/MO-Files.html) · [GNU plural forms](https://www.gnu.org/software/gettext/manual/html_node/Plural-forms.html) · [Python gettext](https://docs.python.org/3/library/gettext.html) · [moonpug callback verification](docs/spike-moonpug.md)
