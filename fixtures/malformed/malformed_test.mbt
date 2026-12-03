///|
fn load_error(bytes : Bytes) -> @moonmo.GettextError raise {
  @test.expect_error(() => @moonmo.Catalog::from_bytes(bytes))
}

///|
test "empty and truncated images report their exact length" {
  for bytes in [empty_file, short_header] {
    match load_error(bytes) {
      Mo(TruncatedHeader(actual_len~)) => assert_eq(actual_len, bytes.length())
      e => fail("unexpected error: \{e}")
    }
  }
}

///|
test "magic and all unsupported revisions" {
  assert_true(load_error(bad_magic) is Mo(InvalidMagic(magic=0)))
  for
    (bytes, major, minor) in [
      (revision_0_1, 0U, 1U),
      (revision_1_0, 1, 0),
      (revision_1_1, 1, 1),
      (revision_2_0, 2, 0),
    ] {
    match load_error(bytes) {
      Mo(UnsupportedRevision(major=a, minor=b)) =>
        assert_eq((a, b), (major, minor))
      e => fail("unexpected error: \{e}")
    }
  }
}

///|
test "64-bit ranges on original, translation and hash tables" {
  assert_true(
    load_error(count_overflow)
    is Mo(
      InvalidTableRange(
        table="original",
        offset=28,
        byte_len=34359738360,
        file_len=48,
      ),
    ),
  )
  assert_true(
    load_error(translation_table_oob)
    is Mo(
      InvalidTableRange(table="translation", offset=48, byte_len=8, file_len=48),
    ),
  )
  assert_true(
    load_error(hash_table_oob)
    is Mo(InvalidTableRange(table="hash", offset=48, byte_len=4, file_len=48)),
  )
}

///|
test "descriptor ends must precede EOF and must not wrap at 32 bits" {
  assert_true(
    load_error(original_end_at_eof)
    is Mo(
      OffsetOutOfBounds(
        table="original",
        index=0,
        offset=44,
        length=4,
        file_len=48,
      ),
    ),
  )
  assert_true(
    load_error(original_end_overflow)
    is Mo(
      OffsetOutOfBounds(
        table="original",
        index=0,
        offset=4294967295,
        length=2,
        file_len=48,
      ),
    ),
  )
}

///|
test "translation terminator byte is checked" {
  assert_true(
    load_error(missing_translation_nul)
    is Mo(
      MissingNulTerminator(table="translation", index=0, expected_nul_at=47),
    ),
  )
}

///|
test "original ordering, shared singular prefixes and embedded NUL count" {
  assert_true(load_error(unsorted_keys) is Mo(UnsortedOriginalTable(index=1)))
  assert_true(load_error(duplicate_keys) is Mo(DuplicateOriginalKey(index=1)))
  assert_true(
    load_error(extra_original_nul)
    is Mo(MalformedPluralOriginal(index=0, nul_count=2)),
  )
}

///|
test "unsupported encodings and undeclared high bytes" {
  for
    (bytes, label) in [
      (charset_iso_8859_1, "ISO-8859-1"),
      (charset_gbk, "GBK"),
      (charset_charset, "CHARSET"),
      (charset_utf_16, "UTF-16"),
      (unspecified_nonascii, "unspecified (non-ASCII bytes present)"),
    ] {
    match load_error(bytes) {
      Mo(UnsupportedCharset(declared~)) => assert_eq(declared, label)
      e => fail("unexpected error: \{e}")
    }
  }
}

///|
test "truncated UTF-8 locates the invalid sequence within its entry" {
  assert_true(
    load_error(truncated_utf8)
    is Mo(InvalidUtf8(table="translation", index=1, byte_offset=1)),
  )
}

///|
test "invalid plural declarations and syntax fail during catalog loading" {
  assert_true(load_error(zero_nplurals) is Plural(InvalidNplurals(value="0")))
  assert_true(
    load_error(missing_assignment)
    is Plural(
      MalformedPluralHeader(
        raw="nplurals=2",
        reason="expected nplurals and plural assignments",
      ),
    ),
  )
  assert_true(
    load_error(incomplete_expression)
    is Plural(
      UnexpectedToken(
        expected="n, decimal integer, ! or (",
        found="end of input",
        pos=2,
      ),
    ),
  )
}

///|
test "65 nested parentheses fail before evaluation" {
  assert_true(load_error(nested_65) is Plural(MaxDepthExceeded(limit=64)))
}

///|
test "runtime division and modulo errors propagate through both checked APIs" {
  for bytes in [division_by_zero, modulo_by_zero] {
    let cat = @moonmo.Catalog::from_bytes(bytes)
    assert_true(
      @test.expect_error(() => cat.try_ngettext_checked("lamp", 1))
      is Plural(DivisionByZero),
    )
    assert_true(
      @test.expect_error(() => cat.try_npgettext_checked("ctx", "lamp", 2))
      is Plural(DivisionByZero),
    )
    assert_eq(cat.ngettext("lamp", "lamps", 1), "lamp")
    assert_eq(cat.npgettext("ctx", "lamp", "lamps", 2), "lamps")
  }
}

///|
test "rule result outside nplurals fails before slot access" {
  let cat = @moonmo.Catalog::from_bytes(invalid_index)
  assert_eq(cat.try_npgettext_checked("ctx", "lamp", 1), Some("many"))
  assert_true(
    @test.expect_error(() => cat.try_ngettext_checked("lamp", 2))
    is Plural(InvalidPluralIndex(index=2, nplurals=2)),
  )
  assert_true(
    @test.expect_error(() => cat.try_npgettext_checked("ctx", "lamp", 2))
    is Plural(InvalidPluralIndex(index=2, nplurals=2)),
  )
}

///|
test "valid but unavailable slot reports the unqualified msgid and both bounds" {
  let cat = @moonmo.Catalog::from_bytes(missing_form)
  assert_eq(cat.try_npgettext_checked("ctx", "lamp", 1), Some("many"))
  for
    err in [
      @test.expect_error(() => cat.try_ngettext_checked("lamp", 2)),
      @test.expect_error(() => cat.try_npgettext_checked("ctx", "lamp", 2)),
    ] {
    assert_true(
      err
      is PluralFormOutOfRange(
        msgid="lamp",
        index=2,
        available_forms=2,
        nplurals=3,
      ),
    )
  }
  assert_eq(cat.npgettext("ctx", "lamp", "lamps", 2), "lamps")
}
