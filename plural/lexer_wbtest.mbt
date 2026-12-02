///|
test "scan every GNU token, skipping ASCII whitespace" {
  let scanner = Lexer::new(
    " \t\r\nn 007 || && == != < <= > >= + - * / % ! ( ) ? :",
  )
  let expected : Array[Token] = [
    Variable,
    Number(7),
    Operator(LogicalOr),
    Operator(LogicalAnd),
    Operator(Eq),
    Operator(NotEq),
    Operator(Lt),
    Operator(LtEq),
    Operator(Gt),
    Operator(GtEq),
    Operator(Add),
    Operator(Sub),
    Operator(Mul),
    Operator(Div),
    Operator(Mod),
    Not,
    LeftParen,
    RightParen,
    Question,
    Colon,
    End,
    End,
  ]
  for token in expected {
    assert_true(scanner.next() == token)
  }
}

///|
test "reject lone operator prefixes and report the offending Unicode character" {
  for
    (s, ch) in [
      ("&", '&'),
      ("|", '|'),
      ("=", '='),
      (";", ';'),
      ("🏮", '🏮'),
    ] {
    let scanner = Lexer::new("n  " + s)
    ignore(scanner.next())
    let err = try {
      ignore(scanner.next())
      None
    } catch {
      e => Some(e)
    }
    assert_eq(err, Some(UnexpectedChar(ch~, pos=3)))
  }
}

///|
test "accept UINT64_MAX and diagnose the whole overflowing literal" {
  let scanner = Lexer::new("18446744073709551615 1844674407370955161600")
  assert_true(scanner.next() == Number(0xffffffffffffffffUL))
  let err = try {
    ignore(scanner.next())
    None
  } catch {
    e => Some(e)
  }
  assert_eq(err, Some(IntegerOverflow(lexeme="1844674407370955161600", pos=21)))
}
