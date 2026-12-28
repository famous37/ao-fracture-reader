#!/usr/bin/env python3
"""Verify only the approved Nonunion reader changes. No writes to dist."""
import argparse,concurrent.futures,hashlib,json,os,pathlib,time,urllib.parse,urllib.request
OLD='4d0a738e4543be3ded787ec0e6fc0d3103bd3bf6560e20b3f8dabf004ff8f565'
NEW='c5220dcdde8e4238bd723cebebc3b440af4587ab2bdebb0c3a5ce5a095b1b301'
OLD_INDEX_SHA='b16e538c2fe6e06677875106668a1ec37a49367522c83a086dfbef4e9046cba3'
SITE='https://famous37.github.io/ao-fracture-reader/'
HEAD='3b617e71bc08934df63cbf3038a004535c8679e6'
RUN=52300515765
ARTIFACT=18050404481
ARTIFACT_SHA='cc7d9db01599404be98d0462932197535b4e7976e7ddb48bf68b2c8a89e489cf'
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
  rel='nonunion/'+safe(x['path']);assert rel not in d and rel!='nonunion/assets-index.json'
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
  rel,wanted=it;url=SITE+urllib.parse.quote(safe(rel),safe='/')+'?nonunion_verify='+nonce
  error=None
  for n in range(attempts):
   try:
    req=urllib.request.Request(url,headers={'Accept-Encoding':'identity','Cache-Control':'no-cache','User-Agent':'Nonunion-reader-release-verifier/1'})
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
  full=inventory(dist);before={k:v for k,v in full.items()if k.startswith('nonunion/')};other={k:v for k,v in full.items()if not k.startswith('nonunion/')}
  assert len(full)==11486 and sum(x['bytes']for x in full.values())==921192441 and invhash(full)=='3400067ffea837eb6a71047e35a24b3ee2d4175642deb8200322e13c331b41e6','unexpected prior whole-site inventory'
  assert len(before)==1102 and sum(x['bytes']for x in before.values())==117963725 and invhash(before)=='6176cab4f8b2b4dd6699ec0f1af07dbcac3fa6bc2163e86584f5536d42c5aa3c','unexpected prior Nonunion'
  assert len(other)==10384 and sum(x['bytes']for x in other.values())==803228716 and invhash(other)=='c8ade9dbf6490d5df259c9803a3027f5589e78bd218bf9a1bc40dd29810aff48','unexpected prior sibling inventory'
  assert all(full.get(k)==v for k,v in pins.items())
  index=load(dist/'nonunion/assets-index.json');m=load(dist/'nonunion/ao/manifest.json');c=load(dist/'nonunion/ao/chunks.json')
  assert index['source_sha256']==m['source_sha256']==OLD and index['pages']==c['pages']==len(m['pages'])==961
  assert index['links']==327 and index['bookmarks']==183 and len(c['chunks'])==41 and len(index['files'])==1101
  assert full['nonunion/assets-index.json']['sha256']==OLD_INDEX_SHA
  oldmap=indexmap(index);assert all(before.get(k)==v for k,v in oldmap.items())
  ancillary={k:v for k,v in before.items()if k not in oldmap and k!='nonunion/assets-index.json'}
  samples={**sibling_samples(other),**{k:v for k,v in pins.items()if k in other}}
  dump(audit/'nonunion-before.json',before);dump(audit/'non-nonunion-before.json',other);dump(audit/'old-indexed-map.json',oldmap);dump(audit/'old-unindexed-ancillary.json',ancillary);dump(audit/'sibling-live-baseline.json',samples);dump(audit/'pre-proof.json',{'prior_head':HEAD,'prior_run':RUN,'prior_artifact':ARTIFACT,'prior_artifact_sha256':ARTIFACT_SHA,'old_book_files':len(before),'sibling_files':len(other),'outside_sha256':invhash(other),'full_files':len(full),'old_book_bytes':sum(z['bytes']for z in before.values()),'site_bytes':sum(z['bytes']for z in full.values())})
  live({**samples,**pins});print('PASS preceding actual pinned artifact and live sibling baseline',len(other),len(before),'site bytes',sum(z['bytes']for z in full.values()),flush=True)
 elif a.stage=='post-build':
  assert a.approved_index_sha and a.allowed_delete
  full=inventory(dist);other={k:v for k,v in full.items()if not k.startswith('nonunion/')};prev=load(audit/'non-nonunion-before.json')
  assert other==prev,'non-Nonunion path or bytes changed'
  index=load(dist/'nonunion/assets-index.json');m=load(dist/'nonunion/ao/manifest.json');c=load(dist/'nonunion/ao/chunks.json');ready=load(dist/'nonunion/ready.json')
  assert full['nonunion/assets-index.json']['sha256']==a.approved_index_sha
  assert index['source_sha256']==m['source_sha256']==ready['source_sha256']==NEW and index['pages']==c['pages']==ready['pages']==len(m['pages'])==964
  assert index['bookmarks']==ready['bookmarks']==len(m['toc'])==187 and index['links']==ready['links']==1097 and index['internal_links']==1095
  assert sum(x['links']for x in m['pages'])==1097
  assert len(c['chunks'])==41 and [n for z in c['chunks']for n in range(z['first'],z['last']+1)]==list(range(1,965))
  current=indexmap(index);current['nonunion/assets-index.json']=full['nonunion/assets-index.json']
  assert all(full.get(k)==v for k,v in current.items())
  old=load(audit/'old-indexed-map.json');anc=load(audit/'old-unindexed-ancillary.json');deletions=load(a.allowed_delete)
  if isinstance(deletions,dict):deletions=deletions.get('deleted',deletions.get('remove',deletions.get('paths',deletions)))
  assert isinstance(deletions,list)
  want_del={str(k['path']if isinstance(k,dict)else k) if str(k['path']if isinstance(k,dict)else k).startswith('nonunion/')else 'nonunion/'+str(k['path']if isinstance(k,dict)else k)for k in deletions}
  assert set(old)-set(current)==want_del and not(set(full)&want_del),'obsolete paths mismatch'
  # Nonindexed historic local book files must remain exactly as before unless indexed now by approved manifest.
  for k,v in anc.items():
   if k not in current:assert full[k]==v,k;current[k]=v
  actual={k:v for k,v in full.items()if k.startswith('nonunion/')};assert actual==current,'extra or missing Nonunion resource'
  assert len(full)==11730 and sum(x['bytes']for x in full.values())==920442993 and invhash(full)=='ce17e6a0ca5fccd40190b5c97a985d45f9b913b6b933458cfb36e69abbd2bd28','unexpected full V4 site inventory'
  dump(audit/'non-nonunion-after.json',other);dump(audit/'nonunion-live-expected.json',current)
  total=sum(x['bytes']for x in full.values());assert total<1_000_000_000,('GitHub Pages site exceeds published 1GB limit',total)
  dump(audit/'post-build-proof.json',{'source_sha256':NEW,'pages':964,'bookmarks':187,'links':1097,'actual_site_bytes':total,'outside_count':len(other),'outside_sha256':invhash(other),'nonunion_count':len(current),'nonunion_sha256':invhash(current),'nonunion_bytes':sum(x['bytes']for x in current.values()),'deleted_paths':sorted(want_del),'approved_index_sha256':a.approved_index_sha})
  print('PASS only Nonunion changed',len(other),'outside paths exact',len(current),'Nonunion paths',total,'site bytes',flush=True)
 else:
  expected=load(audit/'nonunion-live-expected.json');samples=load(audit/'sibling-live-baseline.json');p=load(audit/'post-build-proof.json')
  assert invhash(expected)==p['nonunion_sha256'] and all(k.startswith('nonunion/')for k in expected)
  assert not set(samples)&set(expected)
  live({**samples,**expected},attempts=8);print('PASS live every Nonunion asset + sibling entry probes',len(expected),len(samples),flush=True)
if __name__=='__main__':main()
