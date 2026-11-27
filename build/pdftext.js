// Reads the text layer out of a PDF with macOS's own PDF reader, one page at a time.
// Run:  osascript -l JavaScript build/pdftext.js <file.pdf> <first page> <last page>
// Prints "=== page N ===" then that page's text. The PDF is only read.
ObjC.import("PDFKit");
function run(argv) {
  const doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0]));
  if (!doc || doc.isNil()) return "could not open";
  const n = doc.pageCount;
  const a = Math.max(1, parseInt(argv[1] || "1")), b = Math.min(n, parseInt(argv[2] || String(n)));
  let out = "pages: " + n + "\n";
  for (let i = a; i <= b; i++) {
    const s = doc.pageAtIndex(i - 1).string;
    out += "=== page " + i + " ===\n" + (s && !s.isNil() ? ObjC.unwrap(s) : "") + "\n";
  }
  return out;
}
