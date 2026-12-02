///|
fn words(order : Endianness, values : Array[UInt32]) -> Bytes {
  let buffer = Buffer()
  for value in values {
    match order {
      Little => buffer.write_uint_le(value)
      Big => buffer.write_uint_be(value)
    }
  }
  buffer.to_bytes()
}

///|
fn sample(
  order~ : Endianness = Little,
  magic~ : UInt32 = 0x950412DE,
  revision~ : UInt32 = 0,
  count~ : UInt32 = 1,
  originals~ : UInt32 = 28,
  translations~ : UInt32 = 36,
  hash_size~ : UInt32 = 0,
  hash_offset~ : UInt32 = 0,
  key_len~ : UInt32 = 1,
  key_off~ : UInt32 = 44,
  value_len~ : UInt32 = 1,
  value_off~ : UInt32 = 46,
  strings~ : Bytes = b"k\x00v\x00",
) -> Bytes {
  words(order, [
    magic, revision, count, originals, translations, hash_size, hash_offset, key_len,
    key_off, value_len, value_off,
  ]) +
  strings
}

///|
fn header_error(bytes : Bytes) -> MoError? {
  try {
    ignore(read_header(bytes))
    None
  } catch {
    err => Some(err)
  }
}

///|
fn entry_error(bytes : Bytes, table : StringTable) -> MoError? raise MoError {
  let header = read_header(bytes)
  try {
    ignore(read_string(bytes, header, table, 0))
    None
  } catch {
    err => Some(err)
  }
}

///|
test "recognize both byte orders and read descriptors through the last NUL" {
  for order in [Little, Big] {
    let bytes = sample(order~)
    let header = read_header(bytes)
    assert_eq(header, {
      endianness: order,
      major_revision: 0,
      minor_revision: 0,
      num_strings: 1,
      orig_tab_offset: 28,
      trans_tab_offset: 36,
      hash_tab_size: 0,
      hash_tab_offset: 0,
    })
    assert_eq(read_string(bytes, header, Original, 0).to_owned(), b"k")
    assert_eq(read_string(bytes, header, Translation, 0).to_owned(), b"v")
  }
}

///|
test "zero count permits absent index and hash tables" {
  let bytes = words(Little, [0x950412DE, 0, 0, 0xFFFFFFFF, 0, 0, 0xFFFFFFFF])
  assert_eq(read_header(bytes).num_strings, 0)
}

///|
test "reject all lengths shorter than the 28-byte header" {
  for len in 0..<28 {
    assert_eq(
      header_error(Bytes::make(len, 0)),
      Some(TruncatedHeader(actual_len=len)),
    )
  }
}

///|
test "reject incorrect magic before inspecting revision" {
  assert_eq(
    header_error(sample(magic=0x12345678, revision=1)),
    Some(InvalidMagic(magic=0x12345678)),
  )
}

///|
test "reject unsupported minor and major revisions in both byte orders" {
  for order in [Little, Big] {
    for
      (revision, major, minor) in [
        (1U, 0U, 1U),
        (0x10000, 1, 0),
        (0x10001, 1, 1),
        (0x20000, 2, 0),
      ] {
      assert_eq(
        header_error(sample(order~, revision~)),
        Some(UnsupportedRevision(major~, minor~)),
      )
    }
  }
}

///|
test "validate ranges of nonempty original and translation tables in UInt64" {
  assert_eq(
    header_error(sample(count=0xFFFFFFFF)),
    Some(
      InvalidTableRange(
        table="original",
        offset=28,
        byte_len=34359738360,
        file_len=48,
      ),
    ),
  )
  assert_eq(
    header_error(sample(originals=27)),
    Some(
      InvalidTableRange(table="original", offset=27, byte_len=8, file_len=48),
    ),
  )
  assert_eq(
    header_error(sample(translations=41)),
    Some(
      InvalidTableRange(table="translation", offset=41, byte_len=8, file_len=48),
    ),
  )
  assert_eq(
    header_error(sample(translations=0xFFFFFFFC)),
    Some(
      InvalidTableRange(
        table="translation",
        offset=4294967292,
        byte_len=8,
        file_len=48,
      ),
    ),
  )
}

///|
test "validate the hash table independently of the number of strings" {
  let header = read_header(sample(count=0, hash_size=1, hash_offset=44))
  assert_eq(header.hash_tab_size, 1)
  assert_eq(header.hash_tab_offset, 44)
  for
    (offset, size, byte_len) in [
      (24U, 1U, 4UL),
      (45, 1, 4),
      (28, 0xFFFFFFFF, 17179869180),
    ] {
    assert_eq(
      header_error(sample(count=0, hash_size=size, hash_offset=offset)),
      Some(
        InvalidTableRange(
          table="hash",
          offset=offset.to_uint64(),
          byte_len~,
          file_len=48,
        ),
      ),
    )
  }
}

///|
test "reject string payloads inside the header and sums past the end" {
  for
    (offset, length) in [(27U, 0U), (47, 1), (44, 0xFFFFFFFF), (0xFFFFFFFE, 4)] {
    assert_eq(
      entry_error(sample(key_off=offset, key_len=length), Original),
      Some(
        OffsetOutOfBounds(
          table="original",
          index=0,
          offset=offset.to_uint64(),
          length=length.to_uint64(),
          file_len=48,
        ),
      ),
    )
  }
  assert_eq(
    entry_error(sample(value_off=48, value_len=0), Translation),
    Some(
      OffsetOutOfBounds(
        table="translation",
        index=0,
        offset=48,
        length=0,
        file_len=48,
      ),
    ),
  )
}

///|
test "require a NUL at the exact declared end of both strings" {
  assert_eq(
    entry_error(sample(strings=b"kXv\x00"), Original),
    Some(MissingNulTerminator(table="original", index=0, expected_nul_at=45)),
  )
  assert_eq(
    entry_error(sample(strings=b"k\x00vX"), Translation),
    Some(MissingNulTerminator(table="translation", index=0, expected_nul_at=47)),
  )
  assert_eq(
    entry_error(sample(value_len=0), Translation),
    Some(MissingNulTerminator(table="translation", index=0, expected_nul_at=46)),
  )
}
