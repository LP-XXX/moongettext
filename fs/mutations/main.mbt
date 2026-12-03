///|
/// The framing is test transport. A trap or unexpected error fails the process.
fn exercise(bytes : Bytes) -> Bool raise {
  let cat = @moongettext.Catalog::from_bytes(bytes) catch {
    Mo(_) | Plural(_) => return false
    other => raise other
  }
  check_catalog(cat, bytes)
  true
}

///|
fn run(path : String, expected : String) -> Unit raise {
  let batch = @files.read_file_to_bytes(path)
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
    let valid = exercise(batch[pos:pos + length].to_owned()) catch {
      error => fail("frame \{count}: \{error}")
    }
    if valid {
      accepted += 1
    }
    pos += length
    count += 1
  }
  assert_eq(count.to_string(), expected)
  println(
    "\{count} mutations: \{accepted} accepted, \{count - accepted} typed rejections",
  )
}

///|
fn main {
  guard @env.args() is [_, path, count] else {
    abort("expected bundle and frame count")
  }
  try! run(path, count)
}
