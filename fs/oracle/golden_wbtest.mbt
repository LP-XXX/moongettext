///|
test "every oracle query matches the checked-in golden value" {
  let plan = cases("../fixtures")
  let actual = evaluate("../fixtures", plan)
  assert_eq(actual.length(), plan.length())
  for i, row in actual {
    assert_true(
      row.value == plan[i].value,
      msg="\{row.file} \{@json.to_json(row.query).stringify()}: expected \{plan[i].value.stringify()}, got \{row.value.stringify()}",
    )
  }
}
