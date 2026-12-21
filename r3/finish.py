from pathlib import Path
import json,fitz,hashlib
root=Path('site')
native=root/'native'
for p in (native/'_pdfjs').rglob('*.pdf'):p.unlink()
for p in [root/'reader.js',native/'reader-native.js',native/'reader.js',native/'chunk-engine.js']:
 s=p.read_text().replace("fetch(p);","fetch(p,{cache:'no-cache'});").replace("fetch(m.pages[p-1].src)","fetch(m.pages[p-1].src+'?r3')").replace("'chunks.json',root","'chunks.json?v=r3',root")
 p.write_text(s)
m=json.loads((root/'manifest.json').read_text())
assert m['legacy'][533]==541
assert len(m['pages'])==1076
assert all((root/p['src']).is_file() for p in m['pages'])
assert (root/'manifest.json').read_bytes()==(native/'manifest.json').read_bytes()
index=json.loads((native/'chunks.json').read_text())
assert set(root.rglob('*.pdf'))=={native/c['url'] for c in index['chunks']}
assert len(index['chunks'])==135
for n in (441,442,552):
 c=next(x for x in index['chunks'] if x['first']<=n<=x['last'])
 with fitz.open(native/c['url']) as doc,fitz.open('source.pdf') as original:
  page=doc[n-c['first']]
  assert page.get_text()==original[n-1].get_text()
  assert len(page.get_text().strip())>100
  assert m['pages'][n-1]['links']==len(original[n-1].get_links())
  assert json.loads((root/m['searchChunks'][(n-1)//50]['src']).read_text())[(n-1)%50]==' '.join(page.get_text().split())
print('Verified original sheets and navigation')
