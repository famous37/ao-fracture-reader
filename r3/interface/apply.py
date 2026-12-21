"""Apply the same reader controls to the two verified R3 renderers."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1])
here=Path(__file__).resolve().parent
def edit(path,pairs):
 s=path.read_text()
 for a,b in pairs:
  assert a in s,a
  s=s.replace(a,b)
 path.write_text(s)
v='7.1.0'
edit(root/'index.html',[('7.0.0',v)])
edit(root/'native/web/viewer.html',[('7.0.0',v)])
for native in (False,True):
 base=root/'native' if native else root
 for f in ('desk.css','desk.js'):shutil.copy(here/f,base/f)
 html=base/('index.html' if native else 'classic.html')
 edit(html,[('</head>',f'<link rel="stylesheet" href="desk.css?v={v}"><script defer src="desk.js?v={v}"></script></head>'),('7.0.0' if native else 'v=r3',v if native else 'v='+v),('max="1062"','max="1076"'),('Налаштування читання</strong>','Вигляд сторінки</strong>')])
 core=[("s.normalize(","String(s).normalize("),("entry('Збіг у тексті',c.start+j)","entry(excerpt(texts[j],q),c.start+j)"),("entry('Закладка',p,0,true)","entry(sectionName(p),p,0,true)"),("b.onclick=()=>{panel.close();show(p)}","b.onclick=()=>{rememberJump(p);panel.close();show(p)}"),("Слово або фраза у книзі","Слово, фраза або номер сторінки"),("let m,n=1,zoom=1,fitMode='width'","let m,n=1,zoom=1,fitMode=matchMedia('(min-width:900px) and (min-height:650px)').matches?'height':'width'")]
 ui=[("p.textContent=String(node.page)","p.textContent=pageName(node.page)"),("', сторінка '+node.page","', '+pageName(node.page)"),("title.textContent='Стор. '+n","title.textContent=pageName(n)"),("norm(x.page)===norm(query)","norm(m.pages[x.page-1].label)===norm(query)"),("hint.textContent='Сторінка '+uiProgress.value+' / '+m.pages.length","hint.textContent=pageName(+uiProgress.value)+' · арк. '+uiProgress.value;paintTrack(+uiProgress.value)"),("hint.hidden=true;uiProgress.value=n","hint.hidden=true;uiProgress.value=n;paintTrack(n)")]
 if native:edit(base/'reader-native.js',core+ui)
 else:
  edit(base/'reader.js',core)
  edit(base/'ui.js',ui)
 # Run UI extensions in the same deferred task, even on a warm cache.
 bundle=base/('reader-native.js' if native else 'reader.js')
 files=[bundle]+([] if native else [base/'ui.js'])+[base/'desk.js']
 bundle.write_text('\n;\n'.join(f.read_text() for f in files))
 edit(html,[(f'<script defer src="desk.js?v={v}"></script>','')]+([] if native else [(f'<script src="ui.js?v={v}" defer></script>','')]))
