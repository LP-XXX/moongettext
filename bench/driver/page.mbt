///|
/// The benchmark's five fixed requests have no source-equal translations.
/// Both libraries use the same source sentinel and let moonpug render misses.
fn page_translation(
  lib : String,
  bytes : Bytes,
) -> ((String, String?, Int?) -> String?) raise {
  let lookup : (String, String?, Int?) -> String = match lib {
    "moonmo" => {
      let cat = @moonmo.Catalog::from_bytes(bytes)
      fn(msg, ctx, count) {
        match (ctx, count) {
          (None, None) => cat.gettext(msg)
          (Some(c), None) => cat.pgettext(c, msg)
          (None, Some(n)) => cat.ngettext(msg, msg, n.to_uint64())
          (Some(c), Some(n)) => cat.npgettext(c, msg, msg, n.to_uint64())
        }
      }
    }
    "yan" => {
      let cat = @yan.Catalog::from_mo(bytes)
      fn(msg, ctx, count) {
        match (ctx, count) {
          (None, None) => cat.gettext(msg)
          (Some(c), None) => cat.pgettext(c, msg)
          (None, Some(n)) => try! cat.ngettext(msg, msg, n)
          (Some(c), Some(n)) => try! cat.npgettext(c, msg, msg, n)
        }
      }
    }
    _ => fail("unknown page runtime")
  }
  (msg, ctx, n) => {
    let s = lookup(msg, ctx, n)
    if s == msg { None } else { Some(s) }
  }
}

///|
fn page_template(
  translate : (String, String?, Int?) -> String?,
) -> @pug.Template raise {
  let source = @files.read_file_to_string("page/inventory.html")
  @pug.Env::new(translate~).compile(source[:], name="inventory.html", format=@pug.html)
}

///|
fn page_context() -> Map[String, @pug.Value] {
  { "n": Int(2L), "location": Text("Atelier <Nord> & Est") }
}

///|
fn page_batch(
  template : @pug.Template,
  context : Map[String, @pug.Value],
  ops : Int,
) -> Int raise {
  let mut checksum = 0
  for _ in 0..<ops {
    checksum = checksum + template.render_values(context).length()
  }
  checksum
}

///|
fn page_time(lib : String, bytes : Bytes, ops : Int) -> Unit raise {
  guard ops > 0 else { fail("page batch must be positive") }
  let template = page_template(page_translation(lib, bytes))
  let context = page_context()
  let mut warm = 0
  for _ in 0..<3 {
    warm = page_batch(template, context, ops)
  }
  let start = @clock.monotonic_clock_start()
  let checksum = page_batch(template, context, ops)
  let elapsed = @clock.monotonic_clock_end(start) * 1000.0
  guard warm == checksum else { fail("page warm and measured checksums differ") }
  let out : Json = {
    "elapsed_ns": @json.to_json(elapsed.to_int64().to_double()),
    "batch_ops": @json.to_json(ops),
    "checksum": @json.to_json(checksum),
  }
  println(out.stringify())
}

///|
fn page_verify(
  lib : String,
  bytes : Bytes,
  rest : Array[String],
) -> Unit raise {
  guard rest is [prefix, ops_arg] else { fail("page LIB MO PREFIX OPS") }
  let ops = @json.from_json(@json.parse(ops_arg))
  guard ops > 0 else { fail("page batch must be positive") }
  let translate = page_translation(lib, bytes)
  let trace : Array[Json] = []
  let calls : Array[Int] = []
  let mut total = 0
  let mut capture = false
  let template = page_template((msg, ctx, n) => {
    let answer = translate(msg, ctx, n)
    total = total + 1
    if capture {
      let kind = match (ctx, n) {
        (None, None) => "gettext"
        (Some(_), None) => "pgettext"
        (None, Some(_)) => "ngettext"
        (Some(_), Some(_)) => "npgettext"
      }
      let row : Json = [
        @json.to_json(kind), @json.to_json(ctx), @json.to_json(msg),
        @json.to_json(n), @json.to_json(answer),
      ]
      trace.push(row)
    }
    answer
  })
  let context = page_context()
  let mut rendered = ""
  for batch in 0..<4 {
    let before = total
    for i in 0..<ops {
      capture = batch == 3 && i == 0
      rendered = template.render_values(context)
    }
    calls.push(total - before)
  }
  @files.write_bytes_to_file(prefix + ".html", @utf8.encode(rendered))
  let out : Json = {
    "batch_ops": @json.to_json(ops),
    "batch_callback_counts": @json.to_json(calls),
    "trace": @json.to_json(trace),
  }
  @files.write_bytes_to_file(prefix + ".json", @utf8.encode(out.stringify() + "\n"))
}
