"""Build the official PDF.js viewer with AO reading customizations, without rasterizing the book."""
import hashlib, shutil, sys, zipfile
from pathlib import Path
from pypdf import PdfReader
here=Path(__file__).resolve().parent
pdf,dist,out=map(Path,sys.argv[1:4])
expected="55927a330dd0d424bbc9b5debe436e8bec1633e535708cc6c79d7ff44a8308e9"
with pdf.open("rb") as f:
    assert f.read(5)==b"%PDF-", "Not a PDF"
with pdf.open("rb") as f:
    assert hashlib.file_digest(f,"sha256").hexdigest()==expected, "Source hash mismatch"
reader=PdfReader(pdf)
assert len(reader.pages)==1062
samples=[0,48,908,1061]
text_counts=[len(reader.pages[i].extract_text() or "") for i in samples]
print("Verified pages:",len(reader.pages),"Text character counts:",text_counts)
assert any(x>100 for x in text_counts), "No useful embedded text in sampled pages"
print("PDF outline items:",len(reader.outline))
out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(dist) as z:
    z.extractall(out)
web=out/"web"
viewer=web/"viewer.html"
assert viewer.is_file() and (out/"build").is_dir(), "Unexpected PDF.js package"
s=viewer.read_text(encoding="utf-8")
assert "</head>" in s and "</body>" in s
s=s.replace("</head>",'<meta name="robots" content="noindex,nofollow"><link rel="stylesheet" href="ao.css"></head>',1)
s=s.replace("</body>",'<script src="ao.js"></script></body>',1)
viewer.write_text(s,encoding="utf-8")
for n in ("ao.css","ao.js"):
    shutil.copy2(here/n,web/n)
shutil.copy2(pdf,out/"book.pdf")
(out/"index.html").write_text("""<!doctype html><html lang="uk"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>AO Reader — PDF</title><script>location.replace('web/viewer.html?file=../book.pdf'+(location.hash||'#zoom=page-width'));</script><a href="web/viewer.html?file=../book.pdf#zoom=page-width">Відкрити книгу</a></html>""",encoding="utf-8")
(out/".nojekyll").touch()
assert sum(p.stat().st_size for p in out.rglob("*") if p.is_file())<1_000_000_000
print("Native PDF package built; original PDF preserved byte for byte.")
