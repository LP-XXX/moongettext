///|
fn tally(events : ArrayView[String]) -> (Int32, Int32)? {
  let mut home = 0
  let mut away = 0
  for team in events {
    match team {
      "home" => home += 1
      "away" => away += 1
      _ => return None
    }
  }
  Some((home, away))
}

///|
fn scoreboard(bytes : Bytes, home : Int32, away : Int32) -> String raise {
  let cat = @moongettext.Catalog::from_bytes(bytes)
  fn goals(n : Int32) -> String {
    cat
    .ngettext("{n} goal", "{n} goals", n.to_uint64())
    .replace(old="{n}", new=n.to_string())
  }
  let result = if home == away {
    "Draw"
  } else if home > away {
    "Home wins"
  } else {
    "Away wins"
  }
  [
    cat.gettext("Scoreboard"),
    cat.gettext("Home") + " · " + goals(home),
    cat.gettext("Away") + " · " + goals(away),
    cat.gettext(result),
  ].join("\n")
}

///|
fn main {
  let args = @env.args()
  if args.length() == 1 {
    for i, bytes in [en, fr, cs] {
      if i > 0 {
        println("")
      }
      println(try! scoreboard(bytes, 2, 1))
    }
    return
  }
  let usage = "usage: scoreboard [en|fr|cs [home|away ...]]"
  let bytes = match args[1] {
    "en" => en
    "fr" => fr
    "cs" => cs
    _ => {
      eprintln(usage)
      @env.exit(2)
    }
  }
  match tally(args[2:]) {
    Some((home, away)) => println(try! scoreboard(bytes, home, away))
    None => {
      eprintln(usage)
      @env.exit(2)
    }
  }
}
