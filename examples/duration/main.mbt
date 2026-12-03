///|
fn duration(bytes : Bytes, minutes : UInt64) -> String raise {
  let cat = @moongettext.Catalog::from_bytes(bytes)
  let hours = minutes / 60
  let remainder = minutes % 60
  let h = cat
    .ngettext("{n} hour", "{n} hours", hours)
    .replace(old="{n}", new=hours.to_string())
  let m = cat
    .ngettext("{n} minute", "{n} minutes", remainder)
    .replace(old="{n}", new=remainder.to_string())
  [cat.gettext("Duration"), h, m].join(" · ")
}

///|
fn[T] usage() -> T {
  eprintln("usage: duration [en|zh|fr MINUTES]")
  @env.exit(2)
}

///|
fn main {
  match @env.args() {
    [_] =>
      for bytes in [en, zh, fr] {
        println(try! duration(bytes, 125))
      }
    [_, lang, raw] => {
      let bytes = match lang {
        "en" => en
        "zh" => zh
        "fr" => fr
        _ => usage()
      }
      let minutes = @string.parse_uint64(raw, radix=10) catch { _ => usage() }
      println(try! duration(bytes, minutes))
    }
    _ => usage()
  }
}
