///|
test "empty catalog and zero-row MO fall back on every lookup" {
  let empty_mo = b"\xde\x12\x04\x95" + Bytes::make(24, 0)
  for
    cat in [
      @moongettext.Catalog::empty(),
      @moongettext.Catalog::from_bytes(empty_mo),
    ] {
    assert_eq(cat.len(), 0)
    for key in ["", "Ready", "🏮"] {
      assert_eq(cat.try_gettext(key), None)
      assert_eq(cat.gettext(key), key)
    }
  }
}

///|
test "Catalog preserves the binary reader error and its diagnostic fields" {
  let err = @test.expect_error(() => @moongettext.Catalog::from_bytes(b"bad"))
  match err {
    Mo(TruncatedHeader(actual_len~)) => assert_eq(actual_len, 3)
    e => fail("unexpected error: \{e}")
  }
}
