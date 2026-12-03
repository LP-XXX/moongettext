///|
fn report_sample(elapsed_us : Double, checksum : Int, ops : Int) -> Unit {
  // JSON numbers remain exact for integral nanoseconds throughout this benchmark.
  let elapsed_ns = (elapsed_us * 1000.0).round()
  let result : Json = {
    "elapsed_ns": elapsed_ns, "checksum": checksum, "batch_ops": ops,
  }
  println(result.stringify())
}

///|
fn time_load(lib : String, bytes : Bytes, key : String, ops : Int) -> Unit raise {
  guard ops == 1 else { fail("K_load is frozen at 1") }
  match lib {
    "moonmo" => {
      let start = @clock.monotonic_clock_start()
      let catalog = @moonmo.Catalog::from_bytes(bytes)
      let elapsed = @clock.monotonic_clock_end(start)
      report_sample(elapsed, catalog.gettext(key).length(), ops)
    }
    "yan" => {
      let start = @clock.monotonic_clock_start()
      let catalog = @yan.Catalog::from_mo(bytes)
      let elapsed = @clock.monotonic_clock_end(start)
      report_sample(elapsed, catalog.gettext(key).length(), ops)
    }
    _ => fail("unknown runtime")
  }
}

///|
fn make_query(
  catalog : Runtime,
  scenario : String,
  plan : Plan,
) -> (Int, (Int) -> String raise) raise {
  if scenario == "query_plain" {
    let keys = plan.plain
    let call : (Int) -> String raise = match catalog {
      Moonmo(cat) => i => cat.gettext(keys[i])
      Yan(cat) => i => cat.gettext(keys[i])
    }
    return (keys.length(), call)
  }
  let counts = match scenario {
    "query_plural_simple" => plan.simple
    "query_plural_complex" => plan.complex
    _ => fail("expected plain or plural query scenario")
  }
  let id = plan.singular
  let plural = plan.plural
  let call : (Int) -> String raise = match catalog {
    Moonmo(cat) => {
      let counts_u64 = counts.map(n => n.to_uint64())
      i => cat.ngettext(id, plural, counts_u64[i])
    }
    Yan(cat) => i => cat.ngettext(id, plural, counts[i])
  }
  (counts.length(), call)
}

///|
fn query_batch(ops : Int, width : Int, call : (Int) -> String raise) -> Int raise {
  let mut checksum = 0
  for i in 0..<ops {
    checksum += call(i % width).length()
  }
  checksum
}

///|
fn time_query(
  lib : String,
  scenario : String,
  bytes : Bytes,
  plan : Plan,
  ops : Int,
) -> Unit raise {
  let (width, call) = make_query(load(lib, bytes), scenario, plan)
  guard width > 0 else { fail("empty query sequence") }
  // Each batch starts at index zero, including the three warmups.
  let expected = query_batch(ops, width, call)
  for _ in 0..<2 {
    guard query_batch(ops, width, call) == expected else {
      fail("warmup checksum changed")
    }
  }
  let start = @clock.monotonic_clock_start()
  let checksum = query_batch(ops, width, call)
  let elapsed = @clock.monotonic_clock_end(start)
  guard checksum == expected else { fail("timed checksum changed") }
  report_sample(elapsed, checksum, ops)
}
