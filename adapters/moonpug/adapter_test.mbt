///|
fn render(bytes : Bytes, source : StringView, n : Int32) -> String raise {
  let env = @pug.Env::new(
    translate=@moonpug.make_translator(@moongettext.Catalog::from_bytes(bytes)),
  )
  env
  .compile(source, format=@pug.text)
  .render_values({ "n": Int(n.to_int64()) })
}

///|
let plural_block : String = "{% trans count=n %}lamp{% pluralize %}lamps{% endtrans %}"

///|
let contextual_block : String = "{% trans 'inventory' count=n %}lamp{% pluralize %}lamps{% endtrans %}"

///|
test "dispatch all four trans block forms with a real French catalog" {
  assert_eq(
    render(fr, "{% trans %}Ready{% endtrans %}", 0),
    "Lanterne prête 🏮",
  )
  assert_eq(
    render(fr, "{% trans 'menu' %}Open{% endtrans %}", 0),
    "Ouvrir la carte",
  )
  assert_eq(render(fr, plural_block[:], 0), "lanterne")
  assert_eq(render(fr, contextual_block[:], 2), "🏮 lanternes")
}

///|
test "missing and negative counts delegate source selection and interpolation to moonpug" {
  let source = "{% trans 'shop' count=n %}{{ count }} item{% pluralize %}{{ count }} items{% endtrans %}"
  assert_eq(render(fr, source[:], 1), "1 item")
  assert_eq(render(fr, source[:], 0), "0 items")
  assert_eq(render(fr, plural_block[:], -1), "lamps")
  assert_eq(render(fr, contextual_block[:], -1), "lamps")
}

///|
test "checked failures in either plural branch let the template fall back" {
  assert_eq(render(broken, plural_block[:], 2), "lamps")
  assert_eq(
    render(
      broken, "{% trans 'ctx' count=n %}lamp{% pluralize %}lamps{% endtrans %}",
      2,
    ),
    "lamps",
  )
}

///|
test "explicit empty strings survive both singular and plural rendering" {
  assert_eq(
    render(
      edge, "{% trans %}blank{% endtrans %}|{% trans %}absent{% endtrans %}", 1,
    ),
    "|absent",
  )
  assert_eq(render(edge, plural_block[:], 1), "")
}

///|
test "the same compiled template reads the active catalog on every render" {
  let active = Ref(@moongettext.Catalog::from_bytes(fr))
  let env = @pug.Env::new(translate=@moonpug.make_switchable_translator(active))
  let tpl = env.compile("{% trans %}Ready{% endtrans %}", format=@pug.text)
  assert_eq(tpl.render_values({}), "Lanterne prête 🏮")
  active.val = @moongettext.Catalog::from_bytes(zh)
  assert_eq(tpl.render_values({}), "灯笼就绪 🏮")
}

///|
test "signed callback bounds are checked before converting counts to UInt64" {
  let translate = @moonpug.make_translator(@moongettext.Catalog::from_bytes(fr))
  for ctx in [None, Some("inventory")] {
    assert_eq(translate("lamp", ctx, Some(-2147483648)), None)
    assert_eq(translate("lamp", ctx, Some(-1)), None)
  }
  assert_eq(translate("lamp", None, Some(0)), Some("lanterne"))
  assert_eq(
    translate("lamp", Some("inventory"), Some(2147483647)),
    Some("🏮 lanternes"),
  )
}
