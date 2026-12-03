// Substitute an equal-width rule in the valid MO; descriptor offsets stay intact.

///|
fn with_rule(rule : Bytes) -> Bytes raise {
  let original = b"nplurals=3; plural=n%3;"
  assert_eq(rule.length(), original.length())
  guard explicit_empty_le.find(original) is Some(start) else {
    fail("fixture rule missing")
  }
  explicit_empty_le[:start].to_owned() +
  rule +
  explicit_empty_le[start + original.length():].to_owned()
}

///|
test "checked lookups distinguish invalid index, missing slot and evaluation error" {
  for
    field in [
      b"nplurals=3; plural=n  ;", b"nplurals=4; plural=n%4;", b"nplurals=3; plural=n/0;",
    ] {
    let cat = @moonmo.Catalog::from_bytes(with_rule(field))
    let err = try {
      ignore(cat.try_ngettext_checked("lamp", 3))
      None
    } catch {
      e => Some(e)
    }
    match err {
      Some(Plural(InvalidPluralIndex(index=3, nplurals=3))) =>
        assert_eq(field, b"nplurals=3; plural=n  ;")
      Some(
        PluralFormOutOfRange(
          msgid="lamp",
          index=3,
          available_forms=3,
          nplurals=4,
        ),
      ) => assert_eq(field, b"nplurals=4; plural=n%4;")
      Some(Plural(DivisionByZero)) =>
        assert_eq(field, b"nplurals=3; plural=n/0;")
      _ => fail("unexpected checked lookup error")
    }
    assert_eq(cat.ngettext("lamp", "lamps", 3), "lamps")
    assert_eq(cat.try_ngettext_checked("missing", 3), None)
  }
}

///|
test "ordinary lookup falls back to slot zero when plural(1) is invalid or unavailable" {
  for field in [b"nplurals=3; plural=3  ;", b"nplurals=4; plural=3  ;"] {
    let cat = @moonmo.Catalog::from_bytes(with_rule(field))
    assert_eq(cat.try_gettext("lamp"), Some("first"))
  }
}

///|
test "contextual empty hits and checked failures preserve the public source form" {
  // Replace both neighboring original keys at once, preserving order and table offsets.
  fn with_context(bytes : Bytes) -> @moonmo.Catalog raise {
    let originals = b"blank\x00lamp\x00lamps"
    let contextual = b"a\x04nil\x00z\x04id\x00lamps"
    assert_eq(contextual.length(), originals.length())
    guard bytes.find(originals) is Some(pos) else {
      fail("fixture originals missing")
    }
    @moonmo.Catalog::from_bytes(
      bytes[:pos].to_owned() +
      contextual +
      bytes[pos + originals.length():].to_owned(),
    )
  }

  let hits = with_context(explicit_empty_le)
  assert_eq(hits.try_pgettext("a", "nil"), Some(""))
  assert_eq(hits.pgettext("a", "nil"), "")
  assert_eq(hits.try_npgettext_checked("z", "id", 1), Some(""))
  assert_eq(hits.npgettext("z", "id", "caller plural", 1), "")

  let invalid = with_context(with_rule(b"nplurals=3; plural=3  ;"))
  assert_eq(invalid.npgettext("z", "id", "caller plural", 1), "id")
  assert_eq(invalid.npgettext("z", "id", "caller plural", 2), "caller plural")
}
