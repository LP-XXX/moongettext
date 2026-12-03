///|
#derive(Eq)
priv enum Outcome {
  Value(String?)
  RuleError(@plural.PluralError)
  Short(Int32, Int32, Int32)
}

///|
fn expected_plural(
  cat : @moongettext.Catalog,
  plural : Bool,
  slots : Array[String],
  n : UInt64,
) -> Outcome {
  if !plural {
    return Value(None)
  }
  let index = cat.plural_rule().eval_index(n) catch { e => return RuleError(e) }
  match slots.get(index) {
    None => Short(index, slots.length(), cat.plural_rule().nplurals)
    value => Value(value)
  }
}

///|
fn observed(
  msg : String,
  lookup : () -> String? raise @moongettext.GettextError,
) -> Outcome raise {
  Value(lookup()) catch {
    Plural(e) => RuleError(e)
    PluralFormOutOfRange(msgid~, index~, available_forms~, nplurals~) => {
      assert_eq(msgid, msg)
      Short(index, available_forms, nplurals)
    }
    other => raise other
  }
}

///|
/// Use the validated raw table as an independent reference for binary search,
/// context composition, empty slots and source fallback on accepted inputs.
fn check_catalog(cat : @moongettext.Catalog, bytes : Bytes) -> Unit raise {
  let raw = @mo.parse_mo(bytes)
  assert_eq(cat.len(), raw.entries.length())
  assert_eq(cat.metadata().raw_header, raw.metadata.raw_header)
  assert_eq(cat.try_gettext("\u0000absent"), None)
  assert_eq(cat.ngettext("\u0000absent", "fallback", 0), "fallback")
  for entry in raw.entries {
    let key = @utf8.decode(entry.key_bytes[:])
    let text = @utf8.decode(entry.trans_bytes[:])
    let context = key.split_once("\u0004")
    let msg = match context {
      Some((_, id)) => id.to_owned()
      None => key
    }
    let slots = text.split("\u0000").map(s => s.to_owned()).to_array()
    let ordinary = if entry.plural_orig_bytes is Some(_) {
      let index = cat.plural_rule().eval_index(1) catch { _ => 0 }
      slots.get(index).unwrap_or(slots[0])
    } else {
      text
    }
    assert_eq(cat.try_gettext(key), Some(ordinary))
    assert_eq(cat.gettext(key), ordinary)
    if context is Some((ctx, _)) {
      assert_eq(cat.try_pgettext(ctx.to_owned(), msg), Some(ordinary))
      assert_eq(cat.pgettext(ctx.to_owned(), msg), ordinary)
    }
    for n in [0UL, 1, 2, 11, 0xffffffffffffffff] {
      let plural = entry.plural_orig_bytes is Some(_)
      let expected = expected_plural(cat, plural, slots, n)
      let hit = match expected {
        Value(value) => value
        _ => None
      }
      let fallback = if n == 1 { msg } else { "fallback" }
      let plain_fallback = if n == 1 { key } else { "fallback" }
      assert_true(
        observed(key, () => cat.try_ngettext_checked(key, n)) == expected,
      )
      assert_eq(cat.ngettext(key, "fallback", n), hit.unwrap_or(plain_fallback))
      if context is Some((view, _)) {
        let ctx = view.to_owned()
        assert_true(
          observed(msg, () => cat.try_npgettext_checked(ctx, msg, n)) ==
          expected,
        )
        assert_eq(
          cat.npgettext(ctx, msg, "fallback", n),
          hit.unwrap_or(fallback),
        )
      }
    }
  }
}
