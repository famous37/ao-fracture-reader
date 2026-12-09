/* PDF.js renders source PDF pages at the current scale. No static page image is loaded. */
(() => {
'use strict';
let surface=null,active=null,openToken=0,renderToken=0,task=null,timer=0,lastKey='';
const root=new URL('.',location.href);
const docs=new Map();
let configPromise,enginePromise;
const config=()=>configPromise??=fetch(new URL('chunks.json',root)).then(r=>{if(!r.ok)throw Error('PDF index '+r.status);return r.json()});
const engine=()=>enginePromise??=import(new URL('_pdfjs/build/pdf.mjs',root).href).then(pdf=>{
  pdf.GlobalWorkerOptions.workerSrc=new URL('_pdfjs/build/pdf.worker.mjs',root).href;
  return pdf;
});
function cancelRender(){
  clearTimeout(timer);++renderToken;
  if(task){task.cancel();task=null;}
}
async function getDoc(c,index){
  let entry=docs.get(c.url);
  if(!entry){
    const pdf=await engine();
    entry=docs.get(c.url);
    if(!entry){
      const options={url:new URL(c.url,root).href,disableRange:true,disableStream:true,disableAutoFetch:true,cMapPacked:true,isEvalSupported:false};
      for(const [key,path] of Object.entries(index.assets||{}))options[key]=new URL(path,root).href;
      const loading=pdf.getDocument(options);
      entry={loading,promise:loading.promise};
      docs.set(c.url,entry);
      entry.promise.catch(()=>{if(docs.get(c.url)===entry)docs.delete(c.url)});
    }
  }
  docs.delete(c.url);docs.set(c.url,entry);
  return entry.promise;
}
async function open(n){
  const id=++openToken;
  cancelRender();
  const index=await config();
  const c=index.chunks.find(x=>n>=x.first&&n<=x.last);
  if(!c)throw Error('No PDF chunk for page '+n);
  const doc=await getDoc(c,index);
  const page=await doc.getPage(n-c.first+1);
  if(id!==openToken)return;
  active={n,page,url:c.url};lastKey='';
  // At most the current and most recently visited chunk remain in memory.
  for(const [url,entry] of [...docs]){
    if(docs.size<=2)break;
    if(url!==c.url){docs.delete(url);entry.loading.destroy().catch(()=>{});}
  }
}
async function draw(n){
  if(!surface||!active||active.n!==n)return;
  const width=Math.max(1,surface.clientWidth||surface.parentElement.clientWidth);
  const height=Math.max(1,surface.clientHeight||surface.parentElement.clientHeight);
  const density=Math.min(window.devicePixelRatio||1,3,Math.sqrt(12000000/(width*height)),4096/Math.max(width,height));
  const key=[n,width,height,density].join(':');
  if(key===lastKey&&!surface.hidden)return;
  cancelRender();
  const id=renderToken,page=active.page;
  const base=page.getViewport({scale:1});
  const viewport=page.getViewport({scale:width*density/base.width});
  const temp=document.createElement('canvas');
  temp.width=Math.max(1,Math.ceil(viewport.width));temp.height=Math.max(1,Math.ceil(viewport.height));
  const ctx=temp.getContext('2d',{alpha:false});
  if(!ctx)throw Error('Canvas unavailable');
  const render=page.render({canvasContext:ctx,canvas:temp,viewport,background:'rgb(255,255,255)'});
  task=render;
  try{await render.promise;}catch(e){if(id!==renderToken||e.name==='RenderingCancelledException')return;throw e;}
  finally{if(task===render)task=null;}
  if(id!==renderToken||!active||active.n!==n)return;
  surface.width=temp.width;surface.height=temp.height;
  surface.getContext('2d',{alpha:false}).drawImage(temp,0,0);
  surface.hidden=false;surface.parentElement.classList.add('surface-ready');
  surface.dataset.pdfPage=String(n);surface.dataset.pdfScale=String(viewport.scale);
  lastKey=key;
  temp.width=0;temp.height=0;
}
function schedule(n){
  if(!active||active.n!==n)return;
  clearTimeout(timer);
  timer=setTimeout(()=>draw(n).catch(e=>console.error('PDF zoom render',e)),140);
}
window.aoNative={attach:c=>{surface=c},open,draw,schedule};
})();
