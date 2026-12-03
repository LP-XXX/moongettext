///|
test "checklist counts open tasks and localizes zero, one and two" {
  let completed = ["--done", "A"]
  assert_eq(
    checklist(fr, completed[:]),
    "Liste de tâches\n[x] A\n0 tâche restante",
  )
  let mixed = ["A", "--done", "B"]
  assert_eq(checklist(en, mixed[:]), "Checklist\n[ ] A\n[x] B\n1 task left")
  let open_tasks = ["A", "B"]
  assert_eq(
    checklist(zh, open_tasks[:]),
    "任务清单\n[ ] A\n[ ] B\n剩余 2 项任务",
  )
}
