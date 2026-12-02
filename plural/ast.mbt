///|
#derive(Eq, @debug.Debug)
pub enum UnaryOp {
  LogicalNot
}

///|
#derive(Eq, @debug.Debug)
pub enum PluralExpr {
  VarN
  Literal(UInt64)
  Unary(UnaryOp, PluralExpr)
  Binary(BinaryOp, PluralExpr, PluralExpr)
  Ternary(PluralExpr, PluralExpr, PluralExpr)
}

///|
#derive(Eq, @debug.Debug)
pub struct PluralRule {
  nplurals : Int32
  expr : PluralExpr
  source : String
}

///|
pub impl Show for UnaryOp with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}

///|
pub impl Show for PluralExpr with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}

///|
pub impl Show for PluralRule with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}
