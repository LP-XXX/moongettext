///|
#derive(Eq, @debug.Debug)
pub struct RawEntry {
  key_bytes : Bytes
  plural_orig_bytes : Bytes?
  trans_bytes : Bytes
}

///|
#derive(Eq, @debug.Debug)
pub struct MoFile {
  header : MoHeader
  entries : Array[RawEntry]
  metadata : MoMetadata
}

///|
fn split_original(
  bytes : BytesView,
  index : Int32,
) -> (Bytes, Bytes?) raise MoError {
  guard bytes.find(b"\x00") is Some(first) else {
    return (bytes.to_owned(), None)
  }
  let plural = bytes[first + 1:]
  let mut count = 1
  for byte in plural {
    if byte == 0 {
      count += 1
    }
  }
  if count > 1 {
    raise MalformedPluralOriginal(index~, nul_count=count)
  }
  (bytes[:first].to_owned(), Some(plural.to_owned()))
}

///|
/// Read and validate a revision 0.0 catalog without consulting its hash table.
pub fn parse_mo(bytes : Bytes) -> MoFile raise MoError {
  let header = read_header(bytes)
  let count = header.num_strings.reinterpret_as_int()
  let metadata = if count > 0 &&
    read_string(bytes, header, Original, 0).is_empty() {
    read_metadata(Some(read_string(bytes, header, Translation, 0)))
  } else {
    read_metadata(None)
  }
  let entries : Array[RawEntry] = []
  for i in 0..<count {
    let original = read_string(bytes, header, Original, i)
    let trans = read_string(bytes, header, Translation, i)
    ignore(decode_string(original, "original", i, metadata.charset))
    if i != 0 || metadata.raw_header is None {
      ignore(decode_string(trans, "translation", i, metadata.charset))
    }
    let (key, plural) = split_original(original, i)
    if i > 0 {
      let cmp = entries[i - 1].key_bytes.lexical_compare(key)
      if cmp == 0 {
        raise DuplicateOriginalKey(index=i)
      }
      if cmp > 0 {
        raise UnsortedOriginalTable(index=i)
      }
    }
    entries.push({
      key_bytes: key,
      plural_orig_bytes: plural,
      trans_bytes: trans.to_owned(),
    })
  }
  { header, entries, metadata, }
}

///|
pub impl Show for RawEntry with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}

///|
pub impl Show for MoFile with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}
