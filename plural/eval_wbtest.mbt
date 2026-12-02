///|
test "unsigned arithmetic wraps, comparisons normalize and division truncates" {
  for
    (expr, expected) in [
      ("0-1", 0xffffffffffffffffUL),
      ("18446744073709551615+1", 0),
      ("18446744073709551615*2", 0xfffffffffffffffeUL),
      ("7/2", 3),
      ("7%2", 1),
      ("1!=2", 1),
      ("2==2", 1),
      ("4<3", 0),
      ("4<=4", 1),
      ("4>5", 0),
      ("5>=5", 1),
      ("!!23", 1),
      ("0||12", 1),
      ("7&&9", 1),
      ("!n", 0),
    ] {
    assert_eq(parse_expr(expr).eval(1), expected)
  }
}

///|
test "logical and conditional branches evaluate only the selected operands" {
  for
    (expr, expected) in [
      ("n!=0 && 10/n>1", 0UL),
      ("1 || 1/0", 1),
      ("0 ? 1%0 : 7", 7),
      ("1 ? 9 : 1/0", 9),
    ] {
    assert_eq(parse_expr(expr).eval(0), expected)
  }
  for expr in ["n / 0", "1 && n % (n-n)", "0 || 1/0", "0 ? 1 : 1/0"] {
    let err = try {
      ignore(parse_expr(expr).eval(4))
      None
    } catch {
      e => Some(e)
    }
    assert_eq(err, Some(DivisionByZero))
  }
}

///|
test "evaluation budget counts only visited nodes and resets per call" {
  let mut tree = PluralExpr::Literal(1)
  for _ in 0..<11 {
    tree = Binary(Add, tree, tree)
  }
  let within = Unary(LogicalNot, tree) // 4096 visited nodes
  assert_eq(within.eval(0), 0)
  assert_eq(within.eval(0), 0)
  let over = Unary(LogicalNot, within)
  let err = try {
    ignore(over.eval(0))
    None
  } catch {
    e => Some(e)
  }
  assert_eq(err, Some(EvalLimitExceeded(limit=4096)))
  assert_eq(Ternary(VarN, Literal(3), over).eval(1), 3)
}

///|
test "index is range-checked before narrowing, including one-form languages" {
  assert_eq(PluralRule::parse("nplurals=1; plural=0").eval_index(100), 0)
  let rule = PluralRule::parse("nplurals=3; plural=n")
  for n in [3UL, 0xffffffffffffffffUL] {
    let err = try {
      ignore(rule.eval_index(n))
      None
    } catch {
      e => Some(e)
    }
    assert_eq(err, Some(InvalidPluralIndex(index=n, nplurals=3)))
  }
}
