///|
#derive(Eq, @debug.Debug)
pub suberror GettextError {
  Mo(@mo.MoError)
}

///|
pub impl Show for GettextError with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}
