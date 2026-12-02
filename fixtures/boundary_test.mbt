///|
// Build a catalog in memory so the large input is exercised on Wasm as well.
test "large sorted catalog retains folded plural metadata and long emoji slots" {
  let count = 4097
  let original_table = Buffer()
  let translation_table = Buffer()
  let payload = Buffer()
  let base = 28 + 16 * count
  fn append(table : Buffer, value : Bytes) {
    table.write_uint_le(value.length().reinterpret_as_uint())
    table.write_uint_le((base + payload.length()).reinterpret_as_uint())
    payload.write_bytesview(value)
    payload.write_byte(0)
  }
  let header = "Content-Type: text/plain;\r\n\tcharset=UTF-8\r\nPlural-Forms: nplurals=2;\r\n plural=(n > 1);\r\n"
  let long_text = StringBuilder()
  for _ in 0..<1024 {
    long_text.write_string("🏮")
  }
  let emoji = long_text.to_string()
  append(original_table, b"")
  append(translation_table, @utf8.encode(header))
  for i in 1..<count {
    let key = "key\{10000 + i}"
    append(original_table, @utf8.encode(key + "\u0000items"))
    append(translation_table, @utf8.encode(key + "\u0000" + emoji))
  }
  let image = Buffer()
  for
    word in [
      0x950412deU,
      0,
      count.reinterpret_as_uint(),
      28,
      (28 + count * 8).reinterpret_as_uint(),
      0,
      0,
    ] {
    image.write_uint_le(word)
  }
  image.write_bytesview(original_table.to_bytes())
  image.write_bytesview(translation_table.to_bytes())
  image.write_bytesview(payload.to_bytes())
  let bytes = image.to_bytes()
  assert_true(bytes.length() > 16 * 1024 * 1024)
  let cat = @moongettext.Catalog::from_bytes(bytes)
  assert_eq(cat.len(), count)
  assert_eq(cat.gettext(""), header)
  assert_eq(
    cat.metadata().plural_forms_raw,
    Some("nplurals=2; plural=(n > 1);"),
  )
  for key in ["key10001", "key12048", "key14096"] {
    assert_eq(cat.try_ngettext_checked(key, 0), Some(key))
    assert_eq(cat.try_ngettext_checked(key, 0xffffffffffffffffUL), Some(emoji))
  }
  assert_eq(cat.try_gettext("key14097"), None)
}
