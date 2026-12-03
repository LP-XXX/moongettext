///|
fn main {
  let (path, msg, context) = match @env.args() {
    [_, path, msg] => (path, msg, None)
    [_, path, msg, "--context", ctx] => (path, msg, Some(ctx))
    _ => {
      eprintln("usage: lookup CATALOG.mo MSGID [--context CONTEXT]")
      @env.exit(2)
    }
  }
  let cat = @fs.load_catalog_from_file(path) catch {
    err => {
      eprintln(err)
      @env.exit(1)
    }
  }
  println(
    match context {
      None => cat.gettext(msg)
      Some(ctx) => cat.pgettext(ctx, msg)
    },
  )
}
