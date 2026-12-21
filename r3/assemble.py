from pathlib import Path
import subprocess,sys,shutil
here=Path(__file__).resolve().parent
repo=here.parent
site=Path('site')
for name in ['index.html','style.css','ui.js']:shutil.copy(repo/'ui'/name,site/name)
core=(here/'core.js').read_text().replace("reader:v1:","reader:r3:").replace("s.normalize('NFKC')","s.normalize('NFKC').replace(/[‐‑–—−]/g,'-')").replace("num.textContent=p","num.textContent=m.pages[p-1].label")
core=core.replace("a.title='Перейти до сторінки '+l.page","a.title='Перейти до сторінки '+m.pages[l.page-1].label")
core=core.replace("let hits=0;const total",r"""const label=q.match(/^(?:с(?:тор)?\.?\s*)?(\d+[aа]?)$/u)?.[1]?.replace('а','a');
if(label){const i=m.pages.findIndex(x=>x.label===label);if(i>=0){entry('Друкована сторінка '+label,i+1);$('note').textContent='Аркуш '+(i+1)+' із '+m.pages.length;return}}
let hits=0;const total""").replace('if(q.length<2)',r'if(q.length<2&&!/^\d$/.test(q))')
core=core[:core.rindex("controls();json(")]+r"""
function initial(){
 const h=new URLSearchParams(location.hash.slice(1));
 const p=Number(h.get('p')||h.get('page'));
 const i=m.pages.findIndex(x=>x.label===h.get('s'));
 if(i>=0)return i+1;
 if(p)return h.get('r')==='3'?p:m.legacy[p]||p;
 return read('page',1);
}
controls();json('manifest.json?v=r3').then(data=>{
 m=data;
 try{
  const old=k=>JSON.parse(localStorage.getItem('ao-fracture-reader:v1:'+k));
  if(!read('migrated',false)){
   const a=old('marks');
   if(Array.isArray(a))marks=[...new Set([...marks,...a.map(p=>m.legacy[p]).filter(Number.isInteger)])];
   save('marks',marks);
   if(!read('page',0))save('page',m.legacy[old('page')]||1);
   save('migrated',true);
  }
 }catch{}
 show(initial())
}).catch(()=>status.textContent='Не вдалося завантажити зміст.');
"""
core=core.replace("a.href='#p='+l.page","a.href='#p='+l.page+'&r=3'").replace("if(p)show(+p[1])","if(m)show(initial())")
(site/'reader.js').write_text(core)
ui=(site/'ui.js').read_text().replace("'#p='+n","'#p='+n+'&r=3'").replace("coreControls();","""coreControls();if(m){$('printed').textContent='с. '+m.pages[n-1].label;$('page').ariaLabel='Номер аркуша'}""")
(site/'ui.js').write_text(ui)
html=(site/'index.html').read_text().replace('<div class="count">','<span id="printed"></span><div class="count">')
(site/'index.html').write_text(html)
with (site/'style.css').open('a') as f:f.write('\n#printed{position:absolute;bottom:calc(100% + 7px);left:8px;background:#143247e0;color:white;padding:3px 8px;border-radius:8px;font:12px system-ui;pointer-events:none}.toolbar{position:relative}')
script=(repo/'native-pdf/build_chunks.py').read_text()
script=script[:script.index('with pdf.open')]+script[script.index('source=fitz.open'):]
script=script.replace('1062','1076').replace('1810','2050').replace('1061','1075').replace('6.3.0','7.0.0').replace('6.3.1','7.0.0').replace('chunks/','blocks-r3/').replace('out/"chunks"','out/"blocks-r3"')
script=script.replace('for p in stable.rglob("*"):', 'for p in list(stable.rglob("*")):\n    if out in p.parents:continue')
script=script.replace('str(Path(p["src"]))','str(Path(p["src"]))')
script=script.replace('dest.hash=\'p=\'+p;', 'dest.hash=\'p=\'+p+(params.get("r")==="3"?"&r=3":"");')
tmp=Path('builder.py')
tmp.write_text(script)
shutil.copy(repo/'native-pdf/chunk-engine.js','chunk-engine.js')
subprocess.run([sys.executable,str(tmp),'safe.pdf','dist.zip','native','site'],check=True)
(site/'classic.html').write_text(html.replace('reader.js"','reader.js?v=r3"').replace('v=5.2','v=r3'))
(site/'index.html').write_text((repo/'ui/entry.html').read_text().replace('6.3.0','7.0.0'))
(site/'.nojekyll').touch()
(site/'robots.txt').write_text('User-agent: *\nDisallow: /ao-fracture-reader/\n')
Path('native').rename(site/'native')
