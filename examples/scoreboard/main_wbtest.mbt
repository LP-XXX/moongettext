///|
test "goal events increment the named team and reject unknown teams" {
  assert_eq(tally([]), Some((0, 0)))
  assert_eq(tally(["home", "away", "away"]), Some((1, 2)))
  assert_eq(tally(["home", "other"]), None)
}

///|
test "a match uses the selected catalog for team names, goals and outcome" {
  assert_eq(
    scoreboard(en, 0, 0),
    "Scoreboard\nHome · 0 goals\nAway · 0 goals\nDraw",
  )
  assert_eq(
    scoreboard(fr, 0, 1),
    "Tableau des scores\nDomicile · 0 but\nExtérieur · 1 but\nVictoire à l’extérieur",
  )
  assert_eq(
    scoreboard(cs, 5, 2),
    "Výsledková tabule\nDomácí · 5 gólů\nHosté · 2 góly\nDomácí vítězí",
  )
  assert_eq(
    scoreboard(cs, 1, 0),
    "Výsledková tabule\nDomácí · 1 gól\nHosté · 0 gólů\nDomácí vítězí",
  )
}
