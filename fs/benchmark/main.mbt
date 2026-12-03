///|
fn queries(
  cat : @moongettext.Catalog,
  prefix : String,
  expected : Int32,
) -> Unit raise {
  // A full permutation of suffixes 100000..149999. Allocate keys outside timing.
  let keys = Array::makei(50000, i => {
    prefix + (100000 + i * 7919 % 50000).to_string()
  })
  let mut checksum = 0
  let start = @bench.monotonic_clock_start()
  for _ in 0..<4 {
    for key in keys {
      checksum += cat.gettext(key).length()
    }
  }
  let ns = @bench.monotonic_clock_end(start) * 1000.0 / 200000.0
  assert_eq(checksum, expected * 200000)
  println("\{prefix} \{ns}")
}

///|
fn measure(path : String) -> Unit raise {
  let bytes = @files.read_file_to_bytes(path)
  let start = @bench.monotonic_clock_start()
  let cat = @moongettext.Catalog::from_bytes(bytes)
  let ms = @bench.monotonic_clock_end(start) / 1000.0
  assert_eq(cat.len(), 100001)
  println("build_ms \{ms}")
  queries(cat, "ordinary-", 5)
  queries(cat, "plural-", 3)
  queries(cat, "missing-", 14)
}

///|
fn main {
  guard @env.args() is [_, path] else { abort("expected benchmark MO path") }
  try! measure(path)
}
