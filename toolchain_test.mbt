///|
test "toolchain can execute a byte assertion" {
  let input : Bytes = b"MO"
  assert_eq(input.length(), 2)
}
