///|
const MAX_AST_DEPTH : Int32 = 64

///|
priv struct Parser {
  lexer : Lexer
  mut token : Token
}

///|
fn Parser::advance(self : Parser) -> Unit raise PluralError {
  self.token = self.lexer.next()
}

///|
fn Parser::found(self : Parser) -> String {
  if self.token == End {
    return "end of input"
  }
  self.lexer.input[self.lexer.start:self.lexer.cursor].to_owned()
}

///|
fn Parser::unexpected(self : Parser, expected : String) -> PluralError {
  UnexpectedToken(expected~, found=self.found(), pos=self.lexer.start)
}

///|
fn check_depth(depth : Int32) -> Unit raise PluralError {
  if depth > MAX_AST_DEPTH {
    raise MaxDepthExceeded(limit=MAX_AST_DEPTH)
  }
}

///|
fn BinaryOp::precedence(self : BinaryOp) -> Int32 {
  match self {
    LogicalOr => 2
    LogicalAnd => 3
    Eq | NotEq => 4
    Lt | LtEq | Gt | GtEq => 5
    Add | Sub => 6
    Mul | Div | Mod => 7
  }
}

// Track syntax nesting before descent and tree height during construction.
// Parentheses do not add AST nodes. Left-associative chains do.

///|
fn Parser::primary(
  self : Parser,
  nesting : Int32,
) -> (PluralExpr, Int32) raise PluralError {
  check_depth(nesting)
  match self.token {
    Variable => {
      self.advance()
      (VarN, 0)
    }
    Number(value) => {
      self.advance()
      (Literal(value), 0)
    }
    LeftParen => {
      self.advance()
      let inner = self.expression(1, nesting + 1)
      if self.token != RightParen {
        raise self.unexpected(")")
      }
      self.advance()
      inner
    }
    Not => {
      self.advance()
      let (inner, depth) = self.primary(nesting + 1)
      check_depth(depth + 1)
      (Unary(LogicalNot, inner), depth + 1)
    }
    _ => raise self.unexpected("n, decimal integer, ! or (")
  }
}

///|
fn Parser::expression(
  self : Parser,
  minimum : Int32,
  nesting : Int32,
) -> (PluralExpr, Int32) raise PluralError {
  let (first, height) = self.primary(nesting)
  let mut left = first
  let mut depth = height
  while self.token is Operator(op) && op.precedence() >= minimum {
    self.advance()
    let (right, rhs_depth) = self.expression(op.precedence() + 1, nesting)
    depth = 1 + Int32::max(depth, rhs_depth)
    check_depth(depth)
    left = Binary(op, left, right)
  }
  if minimum == 1 && self.token == Question {
    self.advance()
    let (yes, yes_depth) = self.expression(1, nesting + 1)
    if self.token != Colon {
      raise self.unexpected(":")
    }
    self.advance()
    let (no, no_depth) = self.expression(1, nesting + 1)
    depth = 1 + Int32::max(depth, Int32::max(yes_depth, no_depth))
    check_depth(depth)
    left = Ternary(left, yes, no)
  }
  (left, depth)
}

///|
/// Parse an expression with GNU precedence. Invalid tokens, overflowing literals and excessive nesting raise PluralError.
/// Example: `@plural.parse_expr("n%10")`.
pub fn parse_expr(input : String) -> PluralExpr raise PluralError {
  let lexer = Lexer::new(input)
  let parser = Parser::{ lexer, token: lexer.next(), }
  let (expr, _) = parser.expression(1, 0)
  if parser.token != End {
    raise TrailingTokens(found=parser.found(), pos=lexer.start)
  }
  expr
}
