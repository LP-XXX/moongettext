///|
test "GNU little-endian, big-endian and hashless catalogs answer identically" {
  let header = "Project-Id-Version: MoonGettext 0.1\nLanguage: fr\nMIME-Version: 1.0\n" +
    "Content-Type: text/plain; charset=UTF-8\nContent-Transfer-Encoding: 8bit\n" +
    "Plural-Forms: nplurals=2; plural=(n > 1);\n"
  for bytes in [fr_le, fr_be, fr_nohash] {
    let catalog = @moongettext.Catalog::from_bytes(bytes)
    assert_eq(catalog.len(), 6)
    assert_eq(catalog.try_gettext(""), Some(header))
    assert_eq(catalog.gettext(""), header)
    assert_eq(catalog.try_gettext("Ready"), Some("Lanterne prête 🏮"))
    assert_eq(catalog.gettext("Ready"), "Lanterne prête 🏮")
    assert_eq(catalog.gettext("lamp"), "lanterne")
    // GNU msgfmt omitted the untranslated PO entry. "Open" occurs only in contexts.
    for missing in ["Untranslated", "Open", "lamps", "Read", "ZZZ", "zzzz"] {
      assert_eq(catalog.try_gettext(missing), None)
      assert_eq(catalog.gettext(missing), missing)
    }
  }
}

///|
test "decode basic lookups from all five GNU locale fixtures" {
  for
    (bytes, expected) in [
      (en_le, "Lantern ready 🏮"),
      (zh_be, "灯笼就绪 🏮"),
      (fr_le, "Lanterne prête 🏮"),
      (ru_le, "Фонарь готов 🏮"),
      (pl_nohash, "Latarnia gotowa 🏮"),
    ] {
    let catalog = @moongettext.Catalog::from_bytes(bytes)
    assert_eq(catalog.try_gettext("Ready"), Some(expected))
  }
}

///|
test "both byte orders preserve an explicit empty translation" {
  for bytes in [explicit_empty_le, explicit_empty_be] {
    let catalog = @moongettext.Catalog::from_bytes(bytes)
    assert_eq(catalog.len(), 3)
    assert_eq(catalog.try_gettext("blank"), Some(""))
    assert_eq(catalog.gettext("blank"), "")
    assert_eq(catalog.try_gettext("blank!"), None)
    assert_eq(catalog.gettext("blank!"), "blank!")
  }
}

///|
test "binary search reaches the final context-qualified key" {
  let catalog = @moongettext.Catalog::from_bytes(fr_nohash)
  assert_eq(catalog.try_gettext("menu\u0004Open"), Some("Ouvrir la carte"))
  assert_eq(catalog.try_gettext("status\u0004Open"), Some("Carte ouverte"))
  assert_eq(catalog.try_gettext("status\u0004Ope"), None)
}
