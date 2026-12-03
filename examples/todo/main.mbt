///|
fn checklist(bytes : Bytes, tasks : ArrayView[String]) -> String raise {
  let cat = @moongettext.Catalog::from_bytes(bytes)
  let lines = [cat.gettext("Checklist")]
  let mut remaining = 0
  let mut done = false
  for task in tasks {
    if task == "--done" {
      done = true
    } else if done {
      lines.push("[x] \{task}")
    } else {
      lines.push("[ ] \{task}")
      remaining += 1
    }
  }
  let summary = cat.ngettext(
    "{n} task left",
    "{n} tasks left",
    remaining.to_uint64(),
  )
  lines.push(summary.replace(old="{n}", new=remaining.to_string()))
  lines.join("\n")
}

///|
fn main {
  let args = @env.args()
  if args.length() == 1 {
    let sample = ["README.md", "CHANGELOG.md", "--done", "LICENSE"]
    for i, bytes in [en, zh, fr] {
      if i > 0 {
        println("")
      }
      println(try! checklist(bytes, sample[:]))
    }
    return
  }
  let bytes = match args[1] {
    "en" => en
    "zh" => zh
    "fr" => fr
    _ => {
      eprintln("usage: todo [en|zh|fr [TASK ...] [--done TASK ...]]")
      @env.exit(2)
    }
  }
  println(try! checklist(bytes, args[2:]))
}
