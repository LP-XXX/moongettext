///|
#derive(@json.FromJson)
priv struct Plan {
  plain : Array[String]
  singular : String
  plural : String
  simple : Array[Int]
  complex : Array[Int]
}

///|
fn[Catalog] total(
  bytes : Bytes,
  open_catalog : (Bytes) -> Catalog raise,
  query : (Catalog, Int) -> String raise,
  width : Int,
  ops : Int,
) -> Unit raise {
  guard width > 0 else { fail("empty workload") }
  let mut checksum = 0
  let start = @clock.monotonic_clock_start()
  let catalog = open_catalog(bytes)
  for i in 0..<ops {
    checksum += query(catalog, i % width).length()
  }
  let elapsed = @clock.monotonic_clock_end(start)
  let output : Json = {
    "elapsed_ns": (elapsed * 1000.0).round(),
    "batch_ops": ops, "checksum": checksum,
  }
  println(output.stringify())
}

///|
fn run(args : Array[String]) -> Unit raise {
  guard args is [_, lib, scenario, mo, queries, count] else {
    fail("expected LIB QUERY_SCENARIO MO PLAN N")
  }
  let ops : Int = @json.from_json(@json.parse(count))
  guard ops > 0 else { fail("query count must be positive") }
  let bytes = @files.read_file_to_bytes(mo)
  let plan : Plan = @json.from_json(@json.parse(@files.read_file_to_string(queries)))
  if scenario == "query_plain" {
    let keys = plan.plain
    match lib {
      "moonmo" => total(bytes, b => @moonmo.Catalog::from_bytes(b),
        (cat, i) => cat.gettext(keys[i]), keys.length(), ops)
      "yan" => total(bytes, b => @yan.Catalog::from_mo(b),
        (cat, i) => cat.gettext(keys[i]), keys.length(), ops)
      _ => fail("unknown runtime")
    }
    return
  }
  let counts = match scenario {
    "query_plural_simple" => plan.simple
    "query_plural_complex" => plan.complex
    _ => fail("unknown query scenario")
  }
  let id = plan.singular
  let plural = plan.plural
  match lib {
    "moonmo" => {
      let numbers = counts.map(n => n.to_uint64())
      total(bytes, b => @moonmo.Catalog::from_bytes(b),
        (cat, i) => cat.ngettext(id, plural, numbers[i]), numbers.length(), ops)
    }
    "yan" => total(bytes, b => @yan.Catalog::from_mo(b),
      (cat, i) => cat.ngettext(id, plural, counts[i]), counts.length(), ops)
    _ => fail("unknown runtime")
  }
}

///|
fn main {
  try! run(@env.args())
}
