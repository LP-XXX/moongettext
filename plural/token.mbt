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

pub impl Show for BinaryOp with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}

#derive(Eq, @debug.Debug)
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

#derive(Eq, @debug.Debug)
pub suberror PluralError {
  UnexpectedChar(ch~ : Char, pos~ : Int)
  IntegerOverflow(lexeme~ : String, pos~ : Int)
}

pub impl Show for PluralError with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}
