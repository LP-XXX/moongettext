# Translation asset notices

MoonGettext's checked-in PO and MO fixtures are original project test data
licensed under [Apache-2.0](LICENSE). Their sources and build procedure are
listed in the [fixture README](fixtures/README.md).

## MoonBit documentation review

On 2026-12-03 we reviewed the complete upstream license and the Chinese
introduction catalog at commit `e4a1be7ccb856ddae35d021ce61a6612730bba55`
of [moonbitlang/moonbit-docs](https://github.com/moonbitlang/moonbit-docs/tree/e4a1be7ccb856ddae35d021ce61a6612730bba55).

- The upstream license reserves copyright on prose added before July 4,
  2024. Prose added on or after that date is licensed under CC BY-SA 4.0.
  Apache-2.0 covers code examples, snippets and website code.
  [Full upstream license](https://github.com/moonbitlang/moonbit-docs/blob/e4a1be7ccb856ddae35d021ce61a6612730bba55/LICENSE.md)
- The target PO credits International Digital Economy Academy, 2026. Its
  header refers to the MoonBit package license and contains placeholders
  for the translator and revision date. The October 2026 template
  creation date does not establish when each source passage was added.
  [Target PO header](https://github.com/moonbitlang/moonbit-docs/blob/e4a1be7ccb856ddae35d021ce61a6612730bba55/next/locales/zh_CN/LC_MESSAGES/language/introduction.po#L1-L19)

We selected SPEC §6.3 branch 2. The reviewed evidence does not establish
redistribution rights for the entire translated catalog. The repository
therefore distributes only its own fixtures.

To check a local copy of the upstream PO with GNU `msgfmt`, Python 3 and
MoonBit installed, run the following from the MoonGettext repository.

```sh
python scripts/verify_external_mo.py --po /path/to/moonbit-docs/next/locales/zh_CN/LC_MESSAGES/language/introduction.po
```

The script compiles the PO in a temporary directory and compares every
compiled entry with Python's `GNUTranslations` using the local MoonGettext
reader and its basic Catalog lookup. This includes the metadata key and
the stored translation slots. Counts refer to compiled entries because
`msgfmt` omits untranslated and fuzzy PO entries by default. Evaluation
of plural expressions and the dedicated context APIs belong to later
milestones.
