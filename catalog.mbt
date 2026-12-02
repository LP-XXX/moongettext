///|
priv struct Message {
  key : Bytes
  translation : String
}

///|
/// A read-only catalog indexed by the UTF-8 representation of each lookup key.
pub struct Catalog {
  priv messages : Array[Message]
}

///|
pub fn Catalog::empty() -> Catalog {
  { messages: [], }
}

///|
pub fn Catalog::len(self : Catalog) -> Int32 {
  self.messages.length()
}

///|
/// Construct a catalog from a validated revision 0.0 MO image.
pub fn Catalog::from_bytes(bytes : Bytes) -> Catalog raise GettextError {
  let file = @mo.parse_mo(bytes) catch { e => raise Mo(e) }
  let messages = file.entries.map(fn(entry) {
    let bytes = entry.trans_bytes
    // M1 singular lookups on plural entries use the first stored form.
    // Selection by plural(1) for custom rules depends on the M2 evaluator.
    let singular = match (entry.plural_orig_bytes, bytes.find(b"\x00")) {
      (Some(_), Some(end)) => bytes[:end]
      _ => bytes[:]
    }
    // parse_mo validated the entire translation. A NUL is a UTF-8 boundary.
    { key: entry.key_bytes, translation: @utf8.decode_lossy(singular), }
  })
  { messages, }
}

///|
pub fn Catalog::try_gettext(self : Catalog, msgid : String) -> String? {
  let key = @utf8.encode(msgid)
  let mut low = 0
  let mut high = self.messages.length()
  while low < high {
    let mid = low + (high - low) / 2
    let entry = self.messages[mid]
    let order = entry.key.lexical_compare(key)
    if order == 0 {
      return Some(entry.translation)
    } else if order < 0 {
      low = mid + 1
    } else {
      high = mid
    }
  }
  None
}

///|
pub fn Catalog::gettext(self : Catalog, msgid : String) -> String {
  self.try_gettext(msgid).unwrap_or(msgid)
}
