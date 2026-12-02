# MoonGettext fixtures

All messages and translations here were written for MoonGettext and are licensed under [Apache-2.0](../LICENSE).

The five PO files cover English, Chinese, French, Russian and Polish. Each contains a UTF-8 message with an emoji, two meanings of “Open”, plain and contextual plurals, and an untranslated key. GNU msgfmt omits that untranslated key from its MO output.

Regenerate from the repository root with `python scripts/build_fixtures.py` or pass `--msgfmt PATH`. The committed `mo/{en,zh,fr,ru,pl}_{le,be,nohash}.mo` were compiled directly by **GNU gettext-tools 1.0**. LE and BE include GNU hash tables. The nohash variant is little-endian.

The two valid `malformed/explicit_empty_{le,be}.mo` files are deliberately built with Python's `struct.pack`. They retain the key `blank` with a zero-length translation and the key `lamp` with an empty middle plural slot. This distinguishes a binary hit on an empty string from the omitted PO key.
