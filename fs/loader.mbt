///|
#derive(@debug.Debug)
pub suberror FsLoadError {
  IoError(path~ : String, message~ : String)
  CatalogError(@moongettext.GettextError)
}

///|
pub impl Show for FsLoadError with fn output(self, logger) {
  logger.write_string(@debug.to_string(self))
}

///|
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
