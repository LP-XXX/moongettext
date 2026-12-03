///|
fn demonstrate() -> Unit raise {
  let cat = @moongettext.Catalog::from_bytes(arabic)
  assert_eq(cat.metadata().language, Some("ar"))
  println("[1/2] Loaded embedded big-endian Arabic catalog")
  for (n, slot) in [(0UL, 0), (1, 1), (2, 2), (3, 3), (11, 4), (100, 5)] {
    assert_eq(cat.plural_rule().eval_index(n), slot)
    let hit = cat.try_npgettext_checked("inventory", "lamp", n)
    guard hit is Some(value) else { fail("missing inventory translation") }
    println("  n=\{n} slot=\{slot} \{value}")
  }
  println("[2/2] PASS: selected all six slots")
}

///|
fn main {
  try! demonstrate()
}
