"""Build the existing AO interface with on-demand, non-rasterized PDF chunks."""
import hashlib,json,shutil,sys,zipfile,tempfile,secrets
from pathlib import Path
import pymupdf as fitz
pdf,dist,out,stable=map(Path,sys.argv[1:5])
with pdf.open("rb") as f:
    assert hashlib.file_digest(f,"sha256").hexdigest()=="55927a330dd0d424bbc9b5debe436e8bec1633e535708cc6c79d7ff44a8308e9"
source=fitz.open(pdf)
assert len(source)==1062
manifest=json.loads((stable/"manifest.json").read_text())
assert len(manifest["pages"])==1062 and len(manifest["toc"])==1810
# Keep the stable core, metadata, text index, links and all UI files. Exclude static page images.
page_paths={str(Path(p["src"])) for p in manifest["pages"]}
assert len(page_paths)==1062
out.mkdir(parents=True,exist_ok=True)
for p in stable.rglob("*"):
    if not p.is_file():continue
    rel=p.relative_to(stable)
    if str(rel) in page_paths or p.suffix.lower() in {".webp",".jpg",".jpeg",".png"}:continue
    dest=out/rel
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(p,dest)
assert (out/"reader.js").is_file()
assert (out/"manifest.json").is_file()
here=Path(__file__).resolve().parent
shutil.copy2(here/"chunk-engine.js",out/"chunk-engine.js")
html=(out/"index.html").read_text()
assert '<script src="reader.js" defer></script>' in html
html=html.replace('<script src="reader.js" defer></script>','<script src="chunk-engine.js?v=6.3.0" defer></script><script src="reader.js" defer></script>')
html=html.replace('style.css?v=5.2','style.css?v=6.3.0').replace('ui.js?v=5.2','ui.js?v=6.3.0')
(out/"index.html").write_text(html)
# Use the exact stable UI, altering just its page-surface implementation and page loading.
ui=(out/"ui.js").read_text()
def splice(s,start,end,new):
    a=s.index(start);b=s.index(end,a)
    return s[:a]+new+s[b:]
ui=splice(ui,"  function clearSurface(){","  const editable=t=>",'''  // The canvas is rendered directly from the vector PDF page.
  window.aoNative.attach(surface);
  img.src='data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%221%22 height=%221%22/%3E';
  paper.classList.add('surface-ready');
''')
ui=splice(ui,"      const src=await load(target);","      centerPageStart();",'''      // Retry the requested page once after clearing a failed PDF document.
      for(let attempt=0;;attempt++){
        try{
          await window.aoNative.open(target);if(t!==seq)return;
          paper.hidden=false;fit();
          await window.aoNative.draw(target);if(t!==seq)return;
          if(document.querySelector('#pageSurface').dataset.pdfPage!==String(target))throw Error('PDF render not committed');
          break;
        }catch(error){
          if(t!==seq)return;
          if(attempt)throw error;
          console.warn('Retry native PDF page',target,error);
          await window.aoNative.invalidate(target);if(t!==seq)return;
        }
      }
      img.alt='Сторінка '+target;
''')
old="      links(target,t);trim(target);\n      for(const i of [target-1,target+1])if(i>=1&&i<=m.pages.length)load(i).catch(()=>{});"
assert old in ui
ui=ui.replace(old,"      links(target,t);")
assert "  updateFitControl();\n};" in ui
ui=ui.replace("  updateFitControl();\n};","  updateFitControl();\n  if(!view.hasAttribute('aria-busy'))window.aoNative.schedule(n);\n};",1)
# Native errors are visible in diagnostics but preserve retry behavior.
ui=ui.replace("}catch{if(t===seq){paper.hidden=true;stage.hidden=true;","}catch(error){console.error('Native PDF page',target,error);if(t===seq){paper.hidden=true;stage.hidden=true;")
(out/"ui.js").write_text(ui)
# Keep the classic core's globals, but execute core and enhancements in one
# synchronous classic script. A cached manifest response must never start the
# image-based core before the native show() implementation is installed.
core=(out/"reader.js").read_text(encoding="utf-8")
(out/"reader-native.js").write_text(core+"\n;\n"+ui,encoding="utf-8")
html=(out/"index.html").read_text(encoding="utf-8")
assert '<script src="reader.js" defer></script>' in html
assert '<script src="ui.js?v=6.3.0" defer></script>' in html
html=html.replace('<script src="reader.js" defer></script>','<script src="reader-native.js?v=6.3.1" defer></script>').replace('<script src="ui.js?v=6.3.0" defer></script>','')
(out/"index.html").write_text(html,encoding="utf-8")
# The full source PDF is not part of the website. Each chunk contains PDF objects,
# fonts, vectors and embedded images, not rendered page screenshots. Original links
# are supplied by the identical stable manifest, including cross-chunk destinations.
lib=out/"_pdfjs"
with zipfile.ZipFile(dist) as z:z.extractall(lib)
assert (lib/"build"/"pdf.mjs").is_file()
assert (lib/"build"/"pdf.worker.mjs").is_file()
# Do not ship the generic PDF.js viewer or its download/print interface.
for candidate in (lib/"web").glob("viewer.*"):
    if candidate.is_file():candidate.unlink()
assets={}
for name,key in [("cmaps","cMapUrl"),("standard_fonts","standardFontDataUrl"),("wasm","wasmUrl"),("iccs","iccUrl")]:
    match=next((p for p in lib.rglob(name) if p.is_dir()),None)
    if match:assets[key]=str(match.relative_to(out))+"/"
chunkdir=out/"chunks"
chunkdir.mkdir(exist_ok=True)
stable_size=sum(p.stat().st_size for p in stable.rglob("*") if p.is_file())
limit=980_000_000-stable_size-sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
# Prefer 8-page chunks; allow 12 or 16 only if duplicate font resources would exceed the hosting budget.
for block in (8,12,16):
    for p in chunkdir.glob("*.pdf"):p.unlink()
    chunks=[]
    for start in range(0,len(source),block):
        end=min(start+block,len(source))
        dest=chunkdir/f"{start+1:04d}.pdf"
        sub=fitz.open()
        sub.insert_pdf(source,from_page=start,to_page=end-1,links=False,annots=False)
        # Standard PDF permissions are a deterrent in conforming viewers, not DRM.
        # An empty user password permits reading without a prompt.
        sample=sub[0].get_pixmap(matrix=fitz.Matrix(.5,.5),annots=False).samples if start in (0,48,904) else None
        sub.save(dest,garbage=4,deflate=True,encryption=fitz.PDF_ENCRYPT_AES_256,
                 owner_pw=secrets.token_hex(16),user_pw="",permissions=fitz.PDF_PERM_ACCESSIBILITY)
        sub.close()
        with fitz.open(dest) as verify:
            assert len(verify)==end-start and not verify.needs_pass
            forbidden=fitz.PDF_PERM_PRINT|fitz.PDF_PERM_PRINT_HQ|fitz.PDF_PERM_COPY|fitz.PDF_PERM_MODIFY|fitz.PDF_PERM_ANNOTATE|fitz.PDF_PERM_FORM|fitz.PDF_PERM_ASSEMBLE
            assert not (verify.permissions & forbidden),f"PDF permissions incorrect: {dest}"
            if sample is not None:
                assert verify[0].get_pixmap(matrix=fitz.Matrix(.5,.5),annots=False).samples==sample,"PDF encryption altered visual rendering"
            for i in range(end-start):
                assert abs(verify[i].rect.width-source[start+i].rect.width)<.1
                assert abs(verify[i].rect.height-source[start+i].rect.height)<.1
        chunks.append({"first":start+1,"last":end,"url":str(dest.relative_to(out)),"bytes":dest.stat().st_size})
    total=sum(c["bytes"] for c in chunks)
    print("PDF chunks",block,len(chunks),total,"budget",limit,flush=True)
    if total<limit:break
else:raise RuntimeError("Chunked PDF exceeds Pages budget; stable deployment retained")
for i in (0,48,908,1061):
    c=next(c for c in chunks if c["first"]<=i+1<=c["last"])
    with fitz.open(out/c["url"]) as d:
        assert d[i+1-c["first"]].get_text()==source[i].get_text(),f"Text mismatch on page {i+1}"
assert chunks[-1]["last"]==1062
(out/"chunks.json").write_text(json.dumps({"pages":1062,"chunks":chunks,"assets":assets},ensure_ascii=False))
# Compatibility for bookmarks and cached redirects from the old generic PDF.js viewer.
legacy=out/"web"
legacy.mkdir(exist_ok=True)
(legacy/"viewer.html").write_text("""<!doctype html>
<html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>AO Reader</title>
<style>:root{color-scheme:light dark;background:#e9edf1}@media(prefers-color-scheme:dark){:root{background:#14191f}}</style>
<script>
const params=new URLSearchParams(location.hash.slice(1));
const p=Number(params.get('page')||params.get('p'));
const dest=new URL('../index.html',location.href);
dest.searchParams.set('v','6.3.0');
if(Number.isInteger(p)&&p>=1&&p<=1062)dest.hash='p='+p;
location.replace(dest.href);
</script></head><body><noscript><a href="../index.html?v=6.3.0">Відкрити книгу</a></noscript></body></html>""",encoding="utf-8")
assert not (out/"book.pdf").exists()
(out/"robots.txt").write_text("User-agent: *\nDisallow: /\n",encoding="utf-8")
print("Restricted PDF permissions verified for every chunk.",flush=True)
print("Native chunks verified. Max chunk bytes",max(c["bytes"] for c in chunks),"TOC",len(manifest["toc"]),flush=True)
