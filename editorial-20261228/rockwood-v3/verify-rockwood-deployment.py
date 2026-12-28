#!/usr/bin/env python3
"""Verify only the approved Rockwood reader changes. No writes to dist."""
import argparse,concurrent.futures,hashlib,json,os,pathlib,time,urllib.parse,urllib.request
OLD='ae3e88c8568535a89bcfed59849406e5cd4465fd31093dae7a446af340119d3d'
NEW='5826ea954e95ffb42e8baf2dc8092a7e4afb57e153a77e310b5614ab23b1e931'
OLD_INDEX_SHA='89b49f0a9d61e6f9e8e646fe5d419aef81c83b25c5b672b4cbd5d7144a42f36e'
SITE='https://famous37.github.io/ao-fracture-reader/'
HEAD='e1ee4eab860c60d4c358b54f5fbb65c1cdf29d15'
RUN=52078096257
ARTIFACT=17963447507
ARTIFACT_SHA='c88baf68c0a2dc7ec6f737caf9a69a9d537de3332ab07ccb58c0233e55b92d7e'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return {'bytes':p.stat().st_size,'sha256':h.hexdigest()}
def load(p):return json.loads(p.read_bytes())
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')))
def invhash(d):return hashlib.sha256(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def safe(rel):
 q=pathlib.PurePosixPath(rel);assert not q.is_absolute() and len(q.parts)>0 and all(x not in ('.','..')for x in q.parts)and q.as_posix()==rel,rel
 return rel
def inside(root,rel):
 p=root/safe(rel);assert p.resolve().is_relative_to(root.resolve()) and not p.is_symlink() and p.is_file(),rel
 return p
def inventory(root):
 d={}
 for a,dirs,files in os.walk(root,followlinks=False):
  a=pathlib.Path(a)
  for k in dirs:assert not (a/k).is_symlink(),str(a/k)
  for k in files:
   p=a/k;rel=safe(p.relative_to(root).as_posix());assert p.is_file() and not p.is_symlink(),rel
   d[rel]=digest(p)
 assert d
 return d
def indexmap(I):
 d={}
 for x in I['files']:
  rel='rockwood/'+safe(x['path']);assert rel not in d and rel!='rockwood/assets-index.json'
  d[rel]={k:x[k]for k in ('bytes','sha256')}
 return d
def sibling_samples(other):
 paths={k for k in other if (k.endswith('/ao/manifest.json')or k=='ao/manifest.json'or k=='native/manifest.json'or k=='manifest.json')}
 assert paths
 for m in list(paths):
  base=m[:-len('manifest.json')]
  paths.update(r for r in (base+'index.html',base+'chunks.json',base+'reader-native.js',base+'chunk-engine.js',base+'style.css',base+'reader-v16/reader-native.js',base+'reader-v16/chunk-engine.js',base+'reader-v16/style.css',base+'reader-v16/layout.json')if r in other)
  if base.endswith('ao/'):
   book=base[:-3];paths.update(r for r in (book+'index.html',book+'assets-index.json',book+'ready.json')if r in other)
 paths.update(r for r in ('index.html','ready.json','robots.txt','_reader_pdfjs/build/pdf.mjs','_reader_pdfjs/build/pdf.min.mjs','_reader_pdfjs/build/pdf.worker.mjs','_reader_pdfjs/build/pdf.worker.min.mjs')if r in other)
 return {k:other[k]for k in sorted(paths)}
def live(expected,attempts=5):
 nonce=str(time.time_ns())
 def one(it):
  rel,wanted=it;url=SITE+urllib.parse.quote(safe(rel),safe='/')+'?rockwood_verify='+nonce
  error=None
  for n in range(attempts):
   try:
    req=urllib.request.Request(url,headers={'Accept-Encoding':'identity','Cache-Control':'no-cache','User-Agent':'Rockwood-reader-release-verifier/1'})
    with urllib.request.urlopen(req,timeout=50)as r:
     assert r.geturl().startswith(SITE),r.geturl();h=hashlib.sha256();size=0
     for c in iter(lambda:r.read(1024*1024),b''):h.update(c);size+=len(c)
    if {'bytes':size,'sha256':h.hexdigest()}==wanted:return rel,None
    error=f'hash/size {size}/{h.hexdigest()}'
   except Exception as e:error=type(e).__name__+' '+str(e)
   time.sleep(min(20,2*(n+1)))
  return rel,error
 with concurrent.futures.ThreadPoolExecutor(max_workers=12)as ex:
  errors={}
  for i,(rel,e)in enumerate(ex.map(one,expected.items()),1):
   if e:errors[rel]=e
   if i%250==0:print('Live checked',i,'/',len(expected),'errors',len(errors),flush=True)
 assert not errors,json.dumps(errors,ensure_ascii=False)
 print('PASS actual live',len(expected),'exact resources',flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['pre','post-build','post-live']);p.add_argument('--dist',type=pathlib.Path,default=pathlib.Path('dist'));p.add_argument('--audit',type=pathlib.Path,default=pathlib.Path('audit'));p.add_argument('--baseline',type=pathlib.Path);p.add_argument('--approved-index-sha');p.add_argument('--allowed-delete',type=pathlib.Path);a=p.parse_args();dist=a.dist.resolve();audit=a.audit.resolve()
 if a.stage=='pre':
  pins={safe(x['path']):{k:x[k]for k in ('bytes','sha256')}for x in load(a.baseline)if 'sha256'in x}
  full=inventory(dist);before={k:v for k,v in full.items()if k.startswith('rockwood/')};other={k:v for k,v in full.items()if not k.startswith('rockwood/')}
  assert other and all(full.get(k)==v for k,v in pins.items())
  index=load(dist/'rockwood/assets-index.json');m=load(dist/'rockwood/ao/manifest.json');c=load(dist/'rockwood/ao/chunks.json')
  assert index['source_sha256']==m['source_sha256']==OLD and index['pages']==c['pages']==len(m['pages'])==3351
  assert index['links']==616 and index['bookmarks']==274 and len(c['chunks'])==140 and len(index['files'])==3740
  assert full['rockwood/assets-index.json']['sha256']==OLD_INDEX_SHA
  oldmap=indexmap(index);assert all(before.get(k)==v for k,v in oldmap.items())
  ancillary={k:v for k,v in before.items()if k not in oldmap and k!='rockwood/assets-index.json'}
  samples=sibling_samples(other)
  dump(audit/'rockwood-before.json',before);dump(audit/'non-rockwood-before.json',other);dump(audit/'old-indexed-map.json',oldmap);dump(audit/'old-unindexed-ancillary.json',ancillary);dump(audit/'sibling-live-baseline.json',samples);dump(audit/'pre-proof.json',{'prior_head':HEAD,'prior_run':RUN,'prior_artifact':ARTIFACT,'prior_artifact_sha256':ARTIFACT_SHA,'old_book_files':len(before),'sibling_files':len(other),'outside_sha256':invhash(other),'full_files':len(full),'old_book_bytes':sum(z['bytes']for z in before.values()),'site_bytes':sum(z['bytes']for z in full.values())})
  live({**samples,**pins});print('PASS preceding actual pinned artifact and live sibling baseline',len(other),len(before),'site bytes',sum(z['bytes']for z in full.values()),flush=True)
 elif a.stage=='post-build':
  assert a.approved_index_sha and a.allowed_delete
  full=inventory(dist);other={k:v for k,v in full.items()if not k.startswith('rockwood/')};prev=load(audit/'non-rockwood-before.json')
  assert other==prev,'non-Rockwood path or bytes changed'
  index=load(dist/'rockwood/assets-index.json');m=load(dist/'rockwood/ao/manifest.json');c=load(dist/'rockwood/ao/chunks.json');ready=load(dist/'rockwood/ready.json')
  assert full['rockwood/assets-index.json']['sha256']==a.approved_index_sha
  assert index['source_sha256']==m['source_sha256']==ready['source_sha256']==NEW and index['pages']==c['pages']==ready['pages']==len(m['pages'])==3404
  assert index['bookmarks']==ready['bookmarks']==len(m['toc'])==1201 and index['links']==ready['links']==16515 and index['internal_links']==16502
  assert sum(x['links']for x in m['pages'])==16515
  assert len(c['chunks'])==142 and [n for z in c['chunks']for n in range(z['first'],z['last']+1)]==list(range(1,3405))
  current=indexmap(index);current['rockwood/assets-index.json']=full['rockwood/assets-index.json']
  assert all(full.get(k)==v for k,v in current.items())
  old=load(audit/'old-indexed-map.json');anc=load(audit/'old-unindexed-ancillary.json');deletions=load(a.allowed_delete)
  if isinstance(deletions,dict):deletions=deletions.get('deleted')or deletions.get('remove')or deletions.get('paths')or deletions
  assert isinstance(deletions,list)
  want_del={str(k['path']if isinstance(k,dict)else k) if str(k['path']if isinstance(k,dict)else k).startswith('rockwood/')else 'rockwood/'+str(k['path']if isinstance(k,dict)else k)for k in deletions}
  assert set(old)-set(current)==want_del and not(set(full)&want_del),'obsolete paths mismatch'
  # Nonindexed historic local book files must remain exactly as before unless indexed now by approved manifest.
  for k,v in anc.items():
   if k not in current:assert full[k]==v,k;current[k]=v
  actual={k:v for k,v in full.items()if k.startswith('rockwood/')};assert actual==current,'extra or missing Rockwood resource'
  dump(audit/'non-rockwood-after.json',other);dump(audit/'rockwood-live-expected.json',current)
  total=sum(x['bytes']for x in full.values());assert total<=1_000_000_000,('GitHub Pages site exceeds published 1GB limit',total)
  dump(audit/'post-build-proof.json',{'source_sha256':NEW,'pages':3404,'bookmarks':1201,'links':16515,'actual_site_bytes':total,'outside_count':len(other),'outside_sha256':invhash(other),'rockwood_count':len(current),'rockwood_sha256':invhash(current),'rockwood_bytes':sum(x['bytes']for x in current.values()),'deleted_paths':sorted(want_del),'approved_index_sha256':a.approved_index_sha})
  print('PASS only Rockwood changed',len(other),'outside paths exact',len(current),'Rockwood paths',total,'site bytes',flush=True)
 else:
  expected=load(audit/'rockwood-live-expected.json');samples=load(audit/'sibling-live-baseline.json');p=load(audit/'post-build-proof.json')
  assert invhash(expected)==p['rockwood_sha256'] and all(k.startswith('rockwood/')for k in expected)
  assert not set(samples)&set(expected)
  live({**samples,**expected},attempts=8);print('PASS live every Rockwood asset + sibling entry probes',len(expected),len(samples),flush=True)
if __name__=='__main__':main()
