///|
priv enum Runtime {
  Moonmo(@moonmo.Catalog)
  Yan(@yan.Catalog)
}

///|
fn Runtime::query(self : Runtime, row : Array[Json]) -> String raise {
  match row {
    [String("gettext"), String(id)] =>
      match self {
        Moonmo(cat) => cat.gettext(id)
        Yan(cat) => cat.gettext(id)
      }
    [String("pgettext"), String(ctx), String(id)] =>
      match self {
        Moonmo(cat) => cat.pgettext(ctx, id)
        Yan(cat) => cat.pgettext(ctx, id)
      }
    [String("ngettext"), String(id), String(plural), number] => {
      let n : Int32 = @json.from_json(number)
      guard n >= 0 else { fail("negative count") }
      match self {
        Moonmo(cat) => cat.ngettext(id, plural, n.to_uint64())
        Yan(cat) => cat.ngettext(id, plural, n)
      }
    }
    [String("npgettext"), String(ctx), String(id), String(plural), number] => {
      let n : Int32 = @json.from_json(number)
      guard n >= 0 else { fail("negative count") }
      match self {
        Moonmo(cat) => cat.npgettext(ctx, id, plural, n.to_uint64())
        Yan(cat) => cat.npgettext(ctx, id, plural, n)
      }
    }
    _ => fail("invalid interop query")
  }
}

///|
fn run(args : Array[String]) -> Unit raise {
  match args {
    [_, "compile", po, output] => {
      let entries = @yan.parse_po(@files.read_file_to_string(po))
      @files.write_bytes_to_file(output, @yan.compile_mo_checked(entries))
    }
    [_, name, mo, plan, output] => {
      let bytes = @files.read_file_to_bytes(mo)
      let runtime = match name {
        "moonmo" => Moonmo(@moonmo.Catalog::from_bytes(bytes))
        "yan" => Yan(@yan.Catalog::from_mo(bytes))
        _ => fail("unknown runtime")
      }
      let rows : Array[Array[Json]] = @json.from_json(
        @json.parse(@files.read_file_to_string(plan)),
      )
      let values = rows.map(row => runtime.query(row))
      @files.write_bytes_to_file(
        output,
        @utf8.encode(@json.to_json(values).stringify() + "\n"),
      )
    }
    _ => fail("expected compile PO MO or RUNTIME MO QUERIES OUTPUT")
  }
}

///|
fn main {
  try! run(@env.args())
}
