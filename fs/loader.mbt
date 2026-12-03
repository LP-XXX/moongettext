///|
/// File-adapter failure with path and I/O message or the underlying typed catalog error.
/// Example: `@fs.load_catalog_from_file("fr.mo") catch { _ => return }`.
#derive(@debug.Debug)
pub suberror FsLoadError {
  IoError(path~ : String, message~ : String)
  CatalogError(@moongettext.GettextError)
}

///|
/// Write the diagnostic representation of FsLoadError to a logger.
/// Example: `value.to_string()`.
pub impl Show for FsLoadError with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}

///|
/// Read the named MO and build a Catalog. Raises IoError on read failure or CatalogError on invalid content.
/// Example: `@fs.load_catalog_from_file("fr.mo")`.
pub fn load_catalog_from_file(
  path : String,
) -> @moongettext.Catalog raise FsLoadError {
  let bytes = @files.read_file_to_bytes(path) catch {
    IOError(message) => raise IoError(path~, message~)
  }
  @moongettext.Catalog::from_bytes(bytes) catch {
    err => raise CatalogError(err)
  }
}
