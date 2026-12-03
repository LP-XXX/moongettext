///|
test "minute conversion uses each catalog for the title and both units" {
  assert_eq(duration(en, 60), "Duration · 1 hour · 0 minutes")
  assert_eq(duration(zh, 125), "时长 · 2 小时 · 5 分钟")
  assert_eq(duration(fr, 1), "Durée · 0 heure · 1 minute")
  assert_eq(duration(fr, 125), "Durée · 2 heures · 5 minutes")
}
