// Draws one page of a PDF as a picture, with macOS's own PDF reader, so a line read by machine can be
// checked against the page by eye.
// Run:  osascript -l JavaScript build/pdfpage.js <file.pdf> <page number> <out.png>
ObjC.import("PDFKit"); ObjC.import("AppKit");
function run(argv) {
  const doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0]));
  const page = doc.pageAtIndex(parseInt(argv[1]) - 1);
  const img = page.thumbnailOfSizeForBox($.NSMakeSize(1100, 1424), $.kPDFDisplayBoxMediaBox);
  const rep = $.NSBitmapImageRep.imageRepWithData(img.TIFFRepresentation);
  const png = rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $());
  png.writeToFileAtomically(argv[2], true);
  return "wrote " + argv[2];
}
