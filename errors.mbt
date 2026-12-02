///|
#derive(Eq, @debug.Debug)
pub suberror GettextError {
  Mo(@mo.MoError)
  Plural(@plural.PluralError)
  PluralFormOutOfRange(
    msgid~ : String,
    index~ : Int32,
    available_forms~ : Int32,
    nplurals~ : Int32,
  )
}

///|
pub impl Show for GettextError with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}
