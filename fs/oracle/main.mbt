///|
#derive(FromJson, ToJson)
priv struct Case {
  file : String
  query : Array[Json]
  value : Json
}

///|
fn cases(fixtures : String) -> Array[Case] raise {
  @json.from_json(
    @json.parse(@files.read_file_to_string(fixtures + "/oracle/golden.json")),
  )
}

///|
fn nullable(value : String?) -> Json {
  match value {
    Some(s) => Json::string(s)
    None => Json::null()
  }
}

///|
fn lookup(cat : @moonmo.Catalog, query : Array[Json]) -> Json raise {
  match query {
    [String("metadata")] => {
      let m = cat.metadata()
      {
        "headers": @json.to_json(m.headers),
        "language": nullable(m.language),
        "charset": nullable(m.charset),
        "nplurals": @json.to_json(m.nplurals),
        "plural_forms_raw": nullable(m.plural_forms_raw),
        "raw_header": nullable(m.raw_header),
      }
    }
    [String("gettext"), String(msg)] => @json.to_json(cat.gettext(msg))
    [String("pgettext"), String(ctx), String(msg)] =>
      @json.to_json(cat.pgettext(ctx, msg))
    [String("ngettext"), String(msg), String(pl), n] =>
      @json.to_json(
        cat.ngettext(msg, pl, (@json.from_json(n) : UInt32).to_uint64()),
      )
    [String("npgettext"), String(ctx), String(msg), String(pl), n] =>
      @json.to_json(
        cat.npgettext(ctx, msg, pl, (@json.from_json(n) : UInt32).to_uint64()),
      )
    [String("checked_ngettext"), String(msg), String(_), n] => {
      let count : UInt64 = (@json.from_json(n) : UInt32).to_uint64()
      checked_result(() => cat.try_ngettext_checked(msg, count))
    }
    [String("checked_npgettext"), String(ctx), String(msg), String(_), n] => {
      let count : UInt64 = (@json.from_json(n) : UInt32).to_uint64()
      checked_result(() => cat.try_npgettext_checked(ctx, msg, count))
    }
    _ => fail("unknown oracle query: \{@json.to_json(query).stringify()}")
  }
}

///|
fn checked_result(f : () -> String? raise @moonmo.GettextError) -> Json raise {
  let hit = f() catch {
    Plural(DivisionByZero) => return "DivisionByZero"
    Plural(InvalidPluralIndex(..)) => return "InvalidPluralIndex"
    PluralFormOutOfRange(..) => return "PluralFormOutOfRange"
    other => raise other
  }
  nullable(hit)
}

///|
fn evaluate(fixtures : String, plan : Array[Case]) -> Array[Case] raise {
  let results = []
  let mut previous = ""
  let mut catalog = None
  for row in plan {
    if previous != row.file {
      let bytes = @files.read_file_to_bytes(fixtures + "/" + row.file)
      catalog = Some(@moonmo.Catalog::from_bytes(bytes)) catch { _ => None }
      previous = row.file
    }
    let value : Json = match row.query {
      [String("load")] => @json.to_json(catalog is Some(_))
      _ =>
        match catalog {
          Some(cat) => lookup(cat, row.query)
          None => fail("could not load \{row.file}")
        }
    }
    results.push({ file: row.file, query: row.query, value, })
  }
  results
}

///|
// Node supplies both the executable and the script name in process.argv.
#cfg(target="js")
const ArgvPrefix : Int32 = 2

///|
#cfg(not(target="js"))
const ArgvPrefix : Int32 = 1

///|
fn main {
  let args = @env.args()
  guard args.length() == ArgvPrefix + 2 else {
    abort("expected fixture directory and output file")
  }
  let fixtures = args[ArgvPrefix]
  let output = args[ArgvPrefix + 1]
  let results = try! evaluate(fixtures, cases(fixtures))
  guard !results.is_empty() else { abort("empty oracle query plan") }
  let bytes = @utf8.encode(@json.to_json(results).stringify() + "\n")
  try! @files.write_bytes_to_file(output, bytes)
  println("\{results.length()} rows, \{bytes.length()} bytes")
}
