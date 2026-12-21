"""Render each physical sheet in both readers. Run with a local HTTP server."""
import asyncio,sys
from playwright.async_api import async_playwright
async def run():
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path=sys.argv[2] if len(sys.argv)>2 else None,args=['--no-sandbox'])
  async def sweep(route,start,end):
   count=0
   for lo in range(start,end,96):
    hi=min(end,lo+96)
    page=await browser.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
    await page.goto(sys.argv[1].rstrip('/')+'/'+route+'#p='+str(lo)+'&r=3')
    await page.wait_for_selector('#viewport:not([aria-busy]) #paper.surface-ready #pageSurface',timeout=45000)
    result=await page.evaluate("""async ([lo,hi,classic])=>{
      const out=[];
      for(let i=lo;i<hi;i++){
        await show(i);
        const canvas=document.getElementById('pageSurface');
        if(paper.hidden||canvas.hidden||!canvas.width||!canvas.height||n!==i||
           document.getElementById('page').value!==String(i)||
           (classic?img.src!==await load(i)||!img.complete||!img.naturalWidth:canvas.dataset.pdfPage!==String(i)))
           throw Error('Unrendered sheet '+i);
        if([441,442,552].includes(i)){
           const tiny=document.createElement('canvas');tiny.width=120;tiny.height=160;
           const ctx=tiny.getContext('2d');ctx.drawImage(canvas,0,0,120,160);
           const pixels=ctx.getImageData(0,0,120,160).data;
           if(pixels.filter((v,j)=>j%4===0&&v<232).length<1000)throw Error('Missing page content '+i);
        }
        out.push(i);
      }
      return out;
    }""",[lo,hi,bool(route)])
    assert result==list(range(lo,hi))
    count+=len(result)
    await page.close()
    print(route or 'native',lo,hi-1,'OK',flush=True)
   return count
  counts=await asyncio.gather(*(sweep(route,a,b) for route in ('','classic.html') for a,b in [(1,537),(537,1077)]))
  assert sum(counts)==2152
  print('PASS',counts,sum(counts),flush=True)
  await browser.close()
asyncio.run(run())
