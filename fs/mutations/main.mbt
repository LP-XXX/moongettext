///|
/// The framing is test transport. A trap or unexpected error fails the process.
fn exercise(bytes : Bytes) -> String raise {
  let cat = @moongettext.Catalog::from_bytes(bytes) catch {
    Mo(_) | Plural(_) as err => return "\{err}"
    other => raise other
  }
  check_catalog(cat, bytes)
  "OK"
}

///|
fn run(path : String, expected : String, report : String?) -> Unit raise {
  let batch = @files.read_file_to_bytes(path)
  let outcomes : Array[String] = []
  let mut pos = 0
  let mut count = 0
  let mut accepted = 0
  while pos < batch.length() {
    guard batch.length() - pos >= 4 else { fail("short frame") }
    let length = batch[pos].to_int() |
      (batch[pos + 1].to_int() << 8) |
      (batch[pos + 2].to_int() << 16) |
      (batch[pos + 3].to_int() << 24)
    pos += 4
    guard length >= 0 && length <= batch.length() - pos else {
      fail("invalid frame")
    }
    let outcome = exercise(batch[pos:pos + length].to_owned()) catch {
      error => fail("frame \{count}: \{error}")
    }
    if report is Some(_) {
      outcomes.push(outcome)
    }
    if outcome == "OK" {
      accepted += 1
    }
    pos += length
    count += 1
  }
  assert_eq(count.to_string(), expected)
  if report is Some(output) {
    @files.write_bytes_to_file(output, @utf8.encode(outcomes.join("\n")))
  }
  println(
    "\{count} mutations: \{accepted} accepted, \{count - accepted} typed rejections",
  )
}

///|
fn main {
  match @env.args() {
    [_, path, count] => try! run(path, count, None)
    [_, path, count, output] => try! run(path, count, Some(output))
    _ => abort("expected bundle, frame count and optional report path")
  }
}
