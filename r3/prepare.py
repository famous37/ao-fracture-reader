"""Run from build directory with source.pdf, old.json and site/."""
import fitz,json,hashlib,re
from pathlib import Path
root=Path('site')
def write(name,x):
 (root/name).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')))
assert hashlib.sha256(Path('source.pdf').read_bytes()).hexdigest()=='545fbb728db28ce2cb07f5a84de1931c48e0b99718cd3dc77b80e65b97a82ffa'
d=fitz.open('source.pdf')
assert len(d)==1076
toc=d.get_toc()
assert len(toc)==2050 and all(1<=p<=1076 for l,t,p in toc)
labels=[r['prefix'] for r in d.get_page_labels()]
assert len(labels)==1076
old=json.load(open('old.json'))['toc']
a=[x['page'] for x in old if x['level']==2 and x['page']<1035]
b=[21]+[p for l,t,p in toc if l==1 and re.match(r'^\d+\.',t)]
assert len(a)==len(b)
anchors=dict(zip(a,b))
anchors.update({1:1,2:2,3:18,4:19,5:19,6:20,7:7,10:10,13:14,16:16,17:21,88:91,134:135,334:331,518:525,592:598,1021:1037,1035:1051,1062:1076})
legacy=[0]
for i in range(1,1063):
 k=max(x for x in anchors if x<=i)
 stop=min((x for x in anchors if x>i),default=1063)
 legacy.append(max(anchors[k],min(anchors.get(stop,1077)-1,anchors[k]+i-k)))
m=dict(pages=[],toc=[dict(level=l,page=p,title=t) for l,t,p in toc],linksEndpoint='links/',searchChunks=[],legacy=legacy)
safe=fitz.open()
texts=[]
blocked={441,442,552}
for i,label in enumerate(labels,1):
 src=f'pages/{i:05}.webp'
 links=[]
 if i in blocked:
  p=safe.new_page(width=595,height=794)
  p.insert_font(fontname='sans',fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
  p.insert_text((102,384),'Цей аркуш недоступний у вебвиданні.',fontname='sans',fontsize=17)
  p.get_pixmap().pil_save(str(root/src),format='WEBP')
  texts.append('')
 else:
  p=d[i-1]
  safe.insert_pdf(d,from_page=i-1,to_page=i-1,links=False,annots=False,widgets=False,final=0)
  texts.append(' '.join(p.get_text().split()))
  for x in p.get_links():
   r=x['from']&p.rect
   if r.is_empty:continue
   item=dict(x=r.x0/p.rect.width,y=r.y0/p.rect.height,w=r.width/p.rect.width,h=r.height/p.rect.height)
   if 0<=x.get('page',-1)<1076:item['page']=x['page']+1
   elif re.match('https?://|mailto:',x.get('uri',''),re.I) and 'drive.google' not in x['uri']:item['url']=x['uri']
   else:continue
   links.append(item)
 if links:write(f'links/{i:05}.json',links)
 m['pages'].append(dict(width=p.rect.width,height=p.rect.height,src=src,links=len(links),label=label))
 if i%100==0:print(i,flush=True)
for j in range(0,len(texts),50):
 src=f'search/{j+1:05}.json'
 write(src,texts[j:j+50])
 m['searchChunks'].append(dict(start=j+1,src=src))
write('manifest.json',m)
safe.save('safe.pdf',garbage=2,deflate=True)
