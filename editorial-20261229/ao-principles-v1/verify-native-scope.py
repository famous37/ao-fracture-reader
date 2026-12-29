#!/usr/bin/env python3
import argparse,pathlib,hashlib,json,concurrent.futures,urllib.request,urllib.parse,time
P=pathlib.Path;SITE='https://famous37.github.io/ao-fracture-reader/'
SOURCE='6db1bdcb203129ee464a7331bf22d38a4a7288298707a8b2c5fd3da729c058ce'
OLD_FULL='ce17e6a0ca5fccd40190b5c97a985d45f9b913b6b933458cfb36e69abbd2bd28'
OLD_TARGET='b61773d5ef89744048931245040b208b73ac06570f3b9601bfaa5e3aa273c81b'
OUTSIDE='0c47d173b7d6fb3c3ed4fdd9de6c4656dabc4269d6d1d35e11ef6097bb5e4926'
ANCHORS='63059631457a7ebd445aa6a22838b9e9046a51a8ee863ff1e4dd3b106140cb3d'
def enc(d):return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def canon(d):return hashlib.sha256(enc(d)).hexdigest()
def load(p):return json.loads(p.read_bytes())
def dump(p,d):p.write_bytes(enc(d))
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def total(d):return sum(v['bytes']for v in d.values())
def inventory(root):
 d={}
 for p in sorted(root.rglob('*')):
  assert not p.is_symlink(),p
  if p.is_file():d[p.relative_to(root).as_posix()]={'bytes':p.stat().st_size,'sha256':sha(p)}
 return d
def split(d):
 target={k:v for k,v in d.items()if k=='index.html'or k.startswith('native/')}
 return target,{k:v for k,v in d.items()if k not in target}
def live(want):
 nonce=str(time.time_ns())
 def one(item):
  k,v=item;assert not P(k).is_absolute()and '..'not in P(k).parts
  for i in range(12):
   u=SITE+urllib.parse.quote(k,safe='/')+'?ao-check='+nonce+'-'+str(i)+'-'+str(time.time_ns())
   try:
    req=urllib.request.Request(u,headers={'Cache-Control':'no-cache','Accept-Encoding':'identity'})
    with urllib.request.urlopen(req,timeout=60)as r:
     assert r.geturl().startswith(SITE);h=hashlib.sha256();n=0
     for b in iter(lambda:r.read(1024*1024),b''):h.update(b);n+=len(b)
    got={'bytes':n,'sha256':h.hexdigest()}
    if got==v:return k,None
    err=str((got,v))
   except Exception as e:err=repr(e)
   if i<11:time.sleep(min(30,3*(i+1)))
  return k,err
 with concurrent.futures.ThreadPoolExecutor(max_workers=16)as ex:bad={k:e for k,e in ex.map(one,want.items())if e}
 assert not bad,bad
 print('PASS live exact bytes',len(want),flush=True)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['pre','post-build','post-live']);ap.add_argument('--dist',type=P,default=P('dist'));ap.add_argument('--audit',type=P,default=P('audit'));ap.add_argument('--anchors',type=P);ap.add_argument('--new-map',type=P);ap.add_argument('--new-map-sha');ap.add_argument('--new-size',type=int);ap.add_argument('--manifest-sha');ap.add_argument('--check-live',action='store_true');a=ap.parse_args()
 if a.stage=='pre':
  full=inventory(a.dist);target,outside=split(full)
  assert len(full)==11730 and total(full)==920442993 and canon(full)==OLD_FULL and len(target)==2449 and total(target)==198271698 and canon(target)==OLD_TARGET and len(outside)==9281 and total(outside)==722171295 and canon(outside)==OUTSIDE
  anchor=load(a.anchors);assert len(anchor)==65 and canon(anchor)==ANCHORS and all(outside[k]==v for k,v in anchor.items())
  m=load(a.dist/'native/manifest.json');c=load(a.dist/'native/chunks.json')
  assert len(m['pages'])==c['pages']==1076 and len(c['chunks'])==135 and len(m['toc'])==2050
  assert target['native/manifest.json']['sha256']=='3556d51b74479191ea230b144bb4668ccdb0b82c47c10777f5582175738e0a79'
  assert target['native/chunks.json']['sha256']=='75d381dc7622de575934eae1b1071a91f86e869de1a19f1ad8b44d75bea8084f'
  dump(a.audit/'full-before.json',full);dump(a.audit/'outside-before.json',outside);dump(a.audit/'target-before.json',target);dump(a.audit/'protected-live-anchors.json',anchor)
  if a.check_live:live({**target,**anchor})
  print('PASS pinned exact prior full site',len(full),total(full),flush=True)
 elif a.stage=='post-build':
  full=inventory(a.dist);target,outside=split(full);baseline=load(a.audit/'outside-before.json');assert outside==baseline and canon(outside)==OUTSIDE
  want=load(a.new_map);assert canon(want)==a.new_map_sha and total(want)==a.new_size and target==want
  m=load(a.dist/'native/manifest.json');c=load(a.dist/'native/chunks.json')
  assert target['native/manifest.json']['sha256']==a.manifest_sha and m['source_sha256']==c['source_sha256']==m['approved_private_sha256']==c['approved_private_sha256']==SOURCE
  assert len(m['pages'])==c['pages']==1076 and len(m['toc'])==2050 and sum(x['links']for x in m['pages'])==11717
  assert len(c['chunks'])==135 and [n for q in c['chunks']for n in range(q['first'],q['last']+1)]==list(range(1,1077))
  for q in c['chunks']:
   url=urllib.parse.urlsplit(q['url']);path='native/'+url.path;assert urllib.parse.parse_qs(url.query).get('rev')==[SOURCE[:12]]
   assert target[path]=={'bytes':q['bytes'],'sha256':q['sha256']}
  assert 'native/reader-v16/mini/1.webp'in target and target['native/reader-v16/mini/1.webp']['bytes']>0
  assert all(k in target for k in ['index.html','native/index.html','native/web/viewer.html'])
  for rel in ('index.html','native/web/viewer.html'):
   text=(a.dist/rel).read_text();assert "dest.searchParams.set('v','"+SOURCE[:12]+"')" in text and "dest.searchParams.set('v','7.2.2')" not in text
  assert total(full)<998000000
  dump(a.audit/'native-live-expected.json',target);dump(a.audit/'outside-after.json',outside);dump(a.audit/'size-after.json',{'full_files':len(full),'full_bytes':total(full),'full_sha256':canon(full),'target_count':len(target),'target_bytes':total(target),'target_sha256':canon(target),'outside_count':len(outside),'outside_bytes':total(outside),'outside_sha256':canon(outside),'source_sha256':SOURCE,'manifest_sha256':a.manifest_sha})
  print('PASS isolated native exact',len(target),total(target),'protected',len(outside),'full',total(full),flush=True)
 else:
  t=load(a.audit/'native-live-expected.json');a0=load(a.audit/'protected-live-anchors.json');x=load(a.audit/'size-after.json')
  assert canon(t)==x['target_sha256'] and x['full_bytes']<998000000 and x['source_sha256']==SOURCE
  assert load(a.audit/'outside-before.json')==load(a.audit/'outside-after.json') and canon(load(a.audit/'outside-after.json'))==OUTSIDE and canon(a0)==ANCHORS and not(set(t)&set(a0))
  live({**t,**a0})
if __name__=='__main__':main()
