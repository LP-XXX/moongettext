///|
test "context hits, misses and plural slot selection in three layouts" {
  for bytes in [fr_le, fr_be, fr_nohash] {
    let cat = @moongettext.Catalog::from_bytes(bytes)
    assert_eq(cat.try_pgettext("menu", "Open"), Some("Ouvrir la carte"))
    assert_eq(cat.pgettext("status", "Open"), "Carte ouverte")
    assert_eq(cat.try_pgettext("other", "Open"), None)
    assert_eq(cat.pgettext("other", "Open"), "Open")
    assert_eq(cat.try_pgettext("", "Ready"), None)
    assert_eq(cat.try_ngettext_checked("lamp", 0), Some("lanterne"))
    assert_eq(cat.ngettext("lamp", "ignored", 2), "lanternes")
    assert_eq(
      cat.try_npgettext_checked("inventory", "lamp", 0),
      Some("🏮 lanterne"),
    )
    assert_eq(
      cat.npgettext("inventory", "lamp", "ignored", 2),
      "🏮 lanternes",
    )
    assert_eq(cat.try_npgettext_checked("other", "lamp", 0), None)
    assert_eq(cat.try_ngettext_checked("Ready", 1), None)
    assert_eq(cat.ngettext("absent", "absents", 0), "absents")
    assert_eq(cat.npgettext("other", "lamp", "lamps", 0), "lamps")
    assert_eq(cat.npgettext("other", "lamp", "lamps", 1), "lamp")
  }
}

///|
test "ordinary and plural queries preserve an explicit empty slot" {
  for bytes in [explicit_empty_le, explicit_empty_be] {
    let cat = @moongettext.Catalog::from_bytes(bytes)
    assert_eq(cat.gettext("lamp"), "")
    assert_eq(cat.try_ngettext_checked("lamp", 1), Some(""))
    assert_eq(cat.ngettext("lamp", "lamps", 1), "")
    assert_eq(cat.try_ngettext_checked("lamp", 2), Some("third"))
  }
}

///|
test "metadata exposes the effective rule and keeps its header map private" {
  let cat = @moongettext.Catalog::from_bytes(fr_le)
  let meta = cat.metadata()
  assert_eq(meta.nplurals, 2)
  assert_eq(meta.language, Some("fr"))
  assert_eq(meta.raw_header, cat.try_gettext(""))
  assert_eq(meta.charset, Some("UTF-8"))
  assert_eq(meta.plural_forms_raw, Some("nplurals=2; plural=(n > 1);"))
  meta.headers["language"] = "changed"
  assert_eq(cat.metadata().headers.get("language"), Some("fr"))
  assert_eq(cat.plural_rule().eval_index(0), 0)
  let empty = @moongettext.Catalog::empty()
  assert_eq(empty.metadata().plural_forms_raw, None)
  assert_eq(empty.plural_rule().eval_index(0), 1)
}
