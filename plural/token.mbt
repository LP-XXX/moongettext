///|
#derive(Eq, @debug.Debug)
pub enum BinaryOp {
  LogicalOr
  LogicalAnd
  Eq
  NotEq
  Lt
  LtEq
  Gt
  GtEq
  Add
  Sub
  Mul
  Div
  Mod
}

///|
pub impl Show for BinaryOp with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}

///|
#derive(Eq)
priv enum Token {
  End
  Variable
  Number(UInt64)
  Operator(BinaryOp)
  Not
  LeftParen
  RightParen
  Question
  Colon
}

///|
#derive(Eq, @debug.Debug)
pub suberror PluralError {
  MalformedPluralHeader(raw~ : String, reason~ : String)
  InvalidNplurals(value~ : String)
  UnexpectedToken(expected~ : String, found~ : String, pos~ : Int32)
  TrailingTokens(found~ : String, pos~ : Int32)
  MaxDepthExceeded(limit~ : Int32)
  DivisionByZero
  EvalLimitExceeded(limit~ : Int32)
  InvalidPluralIndex(index~ : UInt64, nplurals~ : Int32)
  UnexpectedChar(ch~ : Char, pos~ : Int32)
  IntegerOverflow(lexeme~ : String, pos~ : Int32)
}

///|
pub impl Show for PluralError with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}
