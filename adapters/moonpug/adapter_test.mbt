///|
fn render(bytes : Bytes, source : StringView, n : Int32) -> String raise {
  let env = @pug.Env::new(
    translate=@moonpug.make_translator(@moonmo.Catalog::from_bytes(bytes)),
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
  let active = Ref(@moonmo.Catalog::from_bytes(fr))
  let env = @pug.Env::new(translate=@moonpug.make_switchable_translator(active))
  let tpl = env.compile("{% trans %}Ready{% endtrans %}", format=@pug.text)
  assert_eq(tpl.render_values({}), "Lanterne prête 🏮")
  active.val = @moonmo.Catalog::from_bytes(zh)
  assert_eq(tpl.render_values({}), "灯笼就绪 🏮")
}

///|
test "signed callback bounds are checked before converting counts to UInt64" {
  let translate = @moonpug.make_translator(@moonmo.Catalog::from_bytes(fr))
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

///|
test "empty catalogs return caller source forms and both callbacks return None" {
  let zero_rows = b"\xde\x12\x04\x95" + Bytes::make(24, 0)
  let active = Ref(@moonmo.Catalog::from_bytes(fr))
  let switchable = @moonpug.make_switchable_translator(active)
  for cat in [@moonmo.Catalog::empty(), @moonmo.Catalog::from_bytes(zero_rows)] {
    active.val = cat
    assert_eq(cat.pgettext("menu", "Open"), "Open")
    for (n, source) in [(1UL, "lamp"), (0UL, "lamps")] {
      assert_eq(cat.ngettext("lamp", "lamps", n), source)
      assert_eq(cat.npgettext("inventory", "lamp", "lamps", n), source)
    }
    for translate in [@moonpug.make_translator(cat), switchable] {
      assert_eq(translate("Open", None, None), None)
      assert_eq(translate("Open", Some("menu"), None), None)
      assert_eq(translate("lamp", None, Some(1)), None)
      assert_eq(translate("lamp", Some("inventory"), Some(0)), None)
    }
  }
}
