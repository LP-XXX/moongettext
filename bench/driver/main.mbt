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
priv enum Runtime {
  Moonmo(@moonmo.Catalog)
  Yan(@yan.Catalog)
}

///|
fn load(name : String, bytes : Bytes) -> Runtime raise {
  match name {
    "moonmo" => Moonmo(@moonmo.Catalog::from_bytes(bytes))
    "yan" => Yan(@yan.Catalog::from_mo(bytes))
    _ => fail("unknown runtime")
  }
}

///|
fn Runtime::gettext(self : Runtime, key : String) -> String {
  match self {
    Moonmo(cat) => cat.gettext(key)
    Yan(cat) => cat.gettext(key)
  }
}

///|
fn Runtime::ngettext(self : Runtime, key : String, plural : String, n : Int) -> String raise {
  match self {
    Moonmo(cat) => cat.ngettext(key, plural, n.to_uint64())
    Yan(cat) => cat.ngettext(key, plural, n)
  }
}

///|
fn read_plan(path : String) -> Plan raise {
  @json.from_json(@json.parse(@files.read_file_to_string(path)))
}

///|
fn clock_probe() -> Unit {
  let mut zeros = 0
  let mut negative = 0
  let mut minimum = 1.0e20
  for _ in 0..<100000 {
    let t = @clock.monotonic_clock_start()
    let ns = @clock.monotonic_clock_end(t) * 1000.0
    if ns == 0.0 {
      zeros += 1
    } else if ns < 0.0 {
      negative += 1
    } else if ns < minimum {
      minimum = ns
    }
  }
  let out : Json = {"samples": 100000, "zero": zeros, "negative": negative,
    "min_positive_ns": minimum}
  println(out.stringify())
}

///|
fn run(args : Array[String]) -> Unit raise {
  match args {
    [_, "clock"] => clock_probe()
    [_, "smoke", lib, s, c, plan_path, output] => {
      let plan = read_plan(plan_path)
      let all : Array[String] = []
      for (path, counts) in [(s, plan.simple), (c, plan.complex)] {
        let catalog = load(lib, @files.read_file_to_bytes(path))
        for key in plan.plain {
          all.push(catalog.gettext(key))
        }
        for n in counts {
          all.push(catalog.ngettext(plan.singular, plan.plural, n))
        }
      }
      @files.write_bytes_to_file(output, @utf8.encode(@json.to_json(all).stringify() + "\n"))
    }
    [_, "time", lib, scenario, mo, plan_path, count] => {
      let ops : Int = @json.from_json(@json.parse(count))
      guard ops > 0 else { fail("batch length must be positive") }
      let bytes = @files.read_file_to_bytes(mo)
      let plan = read_plan(plan_path)
      match scenario {
        "load_simple" | "load_complex" => time_load(lib, bytes, plan.plain[0], ops)
        "page_render" => page_time(lib, bytes, ops)
        _ => time_query(lib, scenario, bytes, plan, ops)
      }
    }
    [_, "page", lib, mo, .. rest] => {
      page_verify(lib, @files.read_file_to_bytes(mo), rest.to_array())
    }
    [_, "first", lib, form, mo, plan_path, kind] => {
      let plan = read_plan(plan_path)
      let bytes = @files.read_file_to_bytes(mo)
      let n = if form == "simple" { plan.simple[0] } else { plan.complex[0] }
      let call : (Runtime) -> String raise = match kind {
        "plain" => cat => cat.gettext(plan.plain[0])
        "plural" => cat => cat.ngettext(plan.singular, plan.plural, n)
        _ => fail("expected plain or plural")
      }
      let load_start = @clock.monotonic_clock_start()
      let cat = load(lib, bytes)
      let load_ns = @clock.monotonic_clock_end(load_start) * 1000.0
      let first_start = @clock.monotonic_clock_start()
      let first = call(cat)
      let first_ns = @clock.monotonic_clock_end(first_start) * 1000.0
      let second_start = @clock.monotonic_clock_start()
      let second = call(cat)
      let second_ns = @clock.monotonic_clock_end(second_start) * 1000.0
      guard first == second else { fail("first query mismatch") }
      let out : Json = {"load_ns": load_ns, "first_ns": first_ns,
        "second_ns": second_ns, "result": first}
      println(out.stringify())
    }
    _ => fail("expected clock; smoke LIB MO-S MO-C PLAN OUT; or first LIB FORM MO PLAN KIND")
  }
}

///|
fn main {
  try! run(@env.args())
}
