///|
priv enum Translation {
  Singular(String)
  Forms(Array[String], String)
}

///|
priv struct Message {
  key : Bytes
  translation : Translation
}

///|
#derive(Eq, @debug.Debug)
pub struct CatalogMetadata {
  language : String?
  charset : String?
  nplurals : Int32
  plural_forms_raw : String?
  raw_header : String?
  headers : Map[String, String]
}

///|
pub impl Show for CatalogMetadata with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}

///|
/// A read-only catalog indexed by the UTF-8 representation of each lookup key.
pub struct Catalog {
  priv messages : Array[Message]
  priv rule : @plural.PluralRule
  priv info : CatalogMetadata
}

///|
pub fn Catalog::empty() -> Catalog {
  let rule = @plural.PluralRule::default_germanic()
  {
    messages: [],
    rule,
    info: {
      language: None,
      charset: None,
      nplurals: rule.nplurals,
      plural_forms_raw: None,
      raw_header: None,
      headers: Map([]),
    },
  }
}

///|
pub fn Catalog::len(self : Catalog) -> Int32 {
  self.messages.length()
}

///|
pub fn Catalog::plural_rule(self : Catalog) -> @plural.PluralRule {
  self.rule
}

///|
pub fn Catalog::metadata(self : Catalog) -> CatalogMetadata {
  { ..self.info, headers: self.info.headers.copy(), }
}

///|
pub fn Catalog::from_bytes(bytes : Bytes) -> Catalog raise GettextError {
  let file = @mo.parse_mo(bytes) catch { e => raise Mo(e) }
  let meta = file.metadata
  let rule = match meta.plural_forms_raw {
    None => @plural.PluralRule::default_germanic()
    Some(value) =>
      @plural.PluralRule::parse(value) catch {
        e => raise Plural(e)
      }
  }
  // Ordinary lookup of any plural entry uses the same plural(1) result.
  let singular_index = rule.eval_index(1) catch { _ => 0 }
  let messages = file.entries.map(fn(entry) {
    // parse_mo validated the complete byte sequence and every NUL is a UTF-8 boundary.
    let text = @utf8.decode_lossy(entry.trans_bytes)
    let translation = match entry.plural_orig_bytes {
      None => Singular(text)
      Some(_) => {
        let forms = text.split("\u0000").map(s => s.to_owned()).to_array()
        Forms(forms, forms.get(singular_index).unwrap_or(forms[0]))
      }
    }
    { key: entry.key_bytes, translation, }
  })
  {
    messages,
    rule,
    info: {
      language: meta.headers.get("language"),
      charset: meta.charset,
      nplurals: rule.nplurals,
      plural_forms_raw: meta.plural_forms_raw,
      raw_header: meta.raw_header,
      headers: meta.headers,
    },
  }
}

///|
fn Catalog::find(self : Catalog, msgid : String) -> Translation? {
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
/// For a plural entry SPEC 2.3 selects plural(1), falling back to slot zero.
pub fn Catalog::try_gettext(self : Catalog, msgid : String) -> String? {
  match self.find(msgid) {
    None => None
    Some(Singular(text)) => Some(text)
    Some(Forms(_, ordinary)) => Some(ordinary)
  }
}

///|
pub fn Catalog::gettext(self : Catalog, msgid : String) -> String {
  self.try_gettext(msgid).unwrap_or(msgid)
}

///|
fn context_key(ctx : String, msgid : String) -> String {
  ctx + "\u0004" + msgid
}

///|
pub fn Catalog::try_pgettext(
  self : Catalog,
  msgctxt : String,
  msgid : String,
) -> String? {
  self.try_gettext(context_key(msgctxt, msgid))
}

///|
pub fn Catalog::pgettext(
  self : Catalog,
  msgctxt : String,
  msgid : String,
) -> String {
  self.try_pgettext(msgctxt, msgid).unwrap_or(msgid)
}

///|
fn Catalog::plural_lookup(
  self : Catalog,
  key : String,
  msgid : String,
  n : UInt64,
) -> String? raise GettextError {
  guard self.find(key) is Some(Forms(forms, _)) else { return None }
  let index = self.rule.eval_index(n) catch { e => raise Plural(e) }
  guard forms.get(index) is Some(form) else {
    raise PluralFormOutOfRange(
      msgid~,
      index~,
      available_forms=forms.length(),
      nplurals=self.rule.nplurals,
    )
  }
  Some(form)
}

///|
pub fn Catalog::try_ngettext_checked(
  self : Catalog,
  msgid : String,
  n : UInt64,
) -> String? raise GettextError {
  self.plural_lookup(msgid, msgid, n)
}

///|
pub fn Catalog::try_npgettext_checked(
  self : Catalog,
  msgctxt : String,
  msgid : String,
  n : UInt64,
) -> String? raise GettextError {
  self.plural_lookup(context_key(msgctxt, msgid), msgid, n)
}

///|
fn source_form(msgid : String, msgid_plural : String, n : UInt64) -> String {
  if n == 1 {
    msgid
  } else {
    msgid_plural
  }
}

///|
pub fn Catalog::ngettext(
  self : Catalog,
  msgid : String,
  msgid_plural : String,
  n : UInt64,
) -> String {
  let value = self.try_ngettext_checked(msgid, n) catch { _ => None }
  value.unwrap_or(source_form(msgid, msgid_plural, n))
}

///|
pub fn Catalog::npgettext(
  self : Catalog,
  msgctxt : String,
  msgid : String,
  msgid_plural : String,
  n : UInt64,
) -> String {
  let value = self.try_npgettext_checked(msgctxt, msgid, n) catch { _ => None }
  value.unwrap_or(source_form(msgid, msgid_plural, n))
}
