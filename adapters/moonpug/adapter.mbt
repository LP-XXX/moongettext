///|
fn translate(
  catalog : @moongettext.Catalog,
  msg : String,
  ctx : String?,
  count : Int32?,
) -> String? {
  match (ctx, count) {
    (None, None) => catalog.try_gettext(msg)
    (Some(ctx), None) => catalog.try_pgettext(ctx, msg)
    (_, Some(n)) if n < 0 => None
    (None, Some(n)) =>
      catalog.try_ngettext_checked(msg, n.to_uint64()) catch {
        _ => None
      }
    (Some(ctx), Some(n)) =>
      catalog.try_npgettext_checked(ctx, msg, n.to_uint64()) catch {
        _ => None
      }
  }
}

///|
/// Capture a fixed catalog for moonpug. Missing keys, negative counts and checked-query errors yield None. Empty hits remain Some("").
/// Example: `@adapter.make_translator(cat)`.
pub fn make_translator(
  catalog : @moongettext.Catalog,
) -> (String, String?, Int32?) -> String? {
  (msg, ctx, count) => translate(catalog, msg, ctx, count)
}

///|
/// Read active.val at every template lookup. Missing keys, negative counts and checked errors yield None.
/// Example: `@adapter.make_switchable_translator(Ref(cat))`.
pub fn make_switchable_translator(
  active : Ref[@moongettext.Catalog],
) -> (String, String?, Int32?) -> String? {
  (msg, ctx, count) => translate(active.val, msg, ctx, count)
}
