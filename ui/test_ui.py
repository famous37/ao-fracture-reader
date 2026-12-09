"""Browser smoke tests against the existing verified, complete static reader."""
import subprocess, sys, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(sys.argv[1]).resolve()
proc=subprocess.Popen([sys.executable,"-m","http.server","8765","--bind","127.0.0.1","--directory",str(root)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
url="http://127.0.0.1:8765/"
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(url,timeout=1).close();break
        except OSError:time.sleep(.2)
    else:raise RuntimeError("Test server unavailable")
    with sync_playwright() as p:
        engine=sys.argv[2] if len(sys.argv)>2 else "chromium"
        browser=getattr(p,engine).launch()
        sizes=[(320,640),(360,800),(390,844),(800,360),(768,1024),(1440,900)] if engine=="chromium" else [(390,844),(800,360),(1440,900)]
        def zoom_click(page, name):
            hidden=not page.locator(name).is_visible()
            if hidden: page.locator("#viewSettingsOpen").click()
            page.locator(name).click()
            if hidden:
                page.locator("#viewSettingsClose").click()
                page.wait_for_function("""() => {
                    const v=document.querySelector('#viewport'),p=document.querySelector('#paper');
                    const r=v.getBoundingClientRect(),b=p.getBoundingClientRect();
                    return Math.abs(b.left+b.width/2-r.left-v.clientLeft-v.clientWidth/2)<4;
                }""",timeout=5000)
        for width,height in sizes:
            ctx=browser.new_context(viewport={"width":width,"height":height},has_touch=width<900,reduced_motion="reduce")
            page=ctx.new_page();errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("console",lambda msg:print("BROWSER",engine,width,height,msg.type,msg.text,flush=True) if msg.type in ("warning","error") and any(key in msg.text for key in ("PDF","pdf","Worker","worker","render")) else None)
            page.on("requestfailed",lambda req:print("REQUEST FAILED",engine,width,height,req.url,req.failure,flush=True))
            page.goto(url+"#p=49")
            expect(page.locator("#paper")).to_be_visible(timeout=30000)
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 49")
            expect(page.locator("#pageSurface")).to_be_visible(timeout=30000)
            assert page.evaluate("getComputedStyle(document.querySelector('#sheet')).pointerEvents === 'none'")
            assert page.evaluate("getComputedStyle(document.querySelector('#sheet')).opacity === '0'")
            assert page.evaluate("""() => {
                const c=document.querySelector('#pageSurface');
                const r=c.getBoundingClientRect();
                const hit=document.elementFromPoint(r.left+3,r.top+3);
                return hit && hit.tagName!=='IMG' && c.width>0 && c.height>0;
            }""")
            for event in ("contextmenu","copy","cut","dragstart","selectstart"):
                assert page.locator("#pageSurface").evaluate(
                    "(el,type)=>!el.dispatchEvent(new Event(type,{bubbles:true,cancelable:true}))", event)
            assert page.locator("#page").evaluate(
                "el=>el.dispatchEvent(new Event('copy',{bubbles:true,cancelable:true}))")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.evaluate("document.querySelector('.toolbar').scrollWidth <= document.querySelector('.toolbar').clientWidth")
            assert page.locator("#prev").bounding_box()["y"]==page.locator("#next").bounding_box()["y"]
            # The page must be centered on every axis where it fits.
            def centered():
                return page.evaluate("""() => {
                    const v=document.querySelector('#viewport'), p=document.querySelector('#paper');
                    const r=v.getBoundingClientRect(), b=p.getBoundingClientRect();
                    return (v.scrollWidth>v.clientWidth+3||Math.abs(b.left+b.width/2-r.left-v.clientWidth/2)<3)
                        && (v.scrollHeight>v.clientHeight+3||Math.abs(b.top+b.height/2-r.top-v.clientHeight/2)<3);
                }""")
            page.wait_for_function("""() => {
                const v=document.querySelector('#viewport'),p=document.querySelector('#paper');
                return p.offsetWidth>0&&Math.abs(p.getBoundingClientRect().left+p.offsetWidth/2-v.getBoundingClientRect().left-v.clientWidth/2)<3;
            }""")
            assert centered(), (engine,width,height,"initial page not centered")

            for control in ("#prev","#next","#mark","#viewSettingsOpen","#toc","#quickSearch","#full"):
                box=page.locator(control).bounding_box()
                assert box["width"]>=43 and box["height"]>=43, (control,box,width,height)
            if width<=600:
                assert page.locator("footer").bounding_box()["height"]<=75
                assert not page.locator("#plus").is_visible()
                page.locator("#viewSettingsOpen").click()
            for control in ("#minus","#fit","#plus"):
                box=page.locator(control).bounding_box()
                assert box["width"]>=43 and box["height"]>=43, (control,box,width,height)
            if width<=600: page.locator("#viewSettingsClose").click()
            # Display controls affect the page only and preserve the source and geometry.
            before_filter=page.locator("#sheet").bounding_box()
            page.locator("#viewSettingsOpen").click()
            page.locator('[data-preset="text"]').click()
            expect(page.locator("#value-contrast")).to_have_text("115%")
            expect(page.locator("#value-sharpness")).to_have_text("20%")
            assert page.evaluate("""() => {
                const f=getComputedStyle(document.querySelector('#pageSurface')).filter;
                return f.includes('ao-sharpen')&&f.includes('contrast(')&&getComputedStyle(document.querySelector('header')).filter==='none';
            }""")
            page.locator("#adjust-brightness").press("End")
            expect(page.locator("#value-brightness")).to_have_text("125%")
            page.locator("#viewSettingsClose").click()
            after_filter=page.locator("#sheet").bounding_box()
            assert abs(before_filter["width"]-after_filter["width"])<1
            page.reload()
            expect(page.locator("#pageSurface")).to_be_visible(timeout=30000)
            page.locator("#viewSettingsOpen").click()
            expect(page.locator("#value-brightness")).to_have_text("125%")
            expect(page.locator("#value-sharpness")).to_have_text("20%")
            page.locator("#resetDisplay").click()
            expect(page.locator("#value-sharpness")).to_have_text("0%")
            assert page.evaluate("getComputedStyle(document.querySelector('#pageSurface')).filter==='none'")
            page.locator("#viewSettingsClose").click()
            expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
            print(f"PASS {engine} display settings {width}x{height}",flush=True)
            if width>=900:
                page.locator("#viewport").focus()
                before=page.locator("#sheet").bounding_box()["width"]
                page.keyboard.press("+")
                page.wait_for_function("w=>document.querySelector('#sheet').getBoundingClientRect().width>w*1.10",arg=before)
                page.keyboard.press("0")
                page.wait_for_function("()=>Math.abs(zoom-1)<0.01")
                page.keyboard.press("PageDown")
                expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 50",timeout=30000)
                page.keyboard.press("PageUp")
                expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 49",timeout=30000)
                expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")

            page.locator("#next").click()
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 50",timeout=30000)
            expect(page.locator("#paper")).to_be_visible()
            expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
            expect(page.locator("#pageSurface")).to_be_visible()
            before=page.locator("#sheet").bounding_box()["width"]
            zoom_click(page, "#plus")
            try:
                page.wait_for_function("w=>document.querySelector('#sheet').getBoundingClientRect().width>w*1.10",arg=before,timeout=5000)
            except Exception:
                print("ZOOM DIAGNOSTIC",page.evaluate("""() => ({
                    width:document.querySelector('#sheet').getBoundingClientRect().width,
                    paper:document.querySelector('#paper').getBoundingClientRect().width,
                    view:document.querySelector('#viewport').clientWidth,
                    inline:document.querySelector('#sheet').style.cssText,
                    zoom:typeof zoom==='undefined'?null:zoom,
                    fitMode:typeof fitMode==='undefined'?null:fitMode
                })"""),"before",before,"errors",errors,flush=True)
                raise
            expect(page.locator("#pageSurface")).to_be_visible()
            # Force overflow, verify center anchor and both edges are reachable.
            for _ in range(3): zoom_click(page, "#plus")
            try:
                page.wait_for_function("""() => {
                    const v=document.querySelector('#viewport'),p=document.querySelector('#paper');
                    const r=v.getBoundingClientRect(),b=p.getBoundingClientRect();
                    return p.offsetWidth>v.clientWidth&&Math.abs(b.left+b.width/2-r.left-v.clientLeft-v.clientWidth/2)<4;
                }""",timeout=5000)
            except Exception:
                print("CENTER DIAGNOSTIC",engine,width,height,page.evaluate("""() => {
                    const v=document.querySelector('#viewport'),p=document.querySelector('#paper');
                    return {zoom,fitMode,clientWidth:v.clientWidth,clientHeight:v.clientHeight,
                        scrollWidth:v.scrollWidth,scrollLeft:v.scrollLeft,paper:p.getBoundingClientRect().toJSON(),
                        view:v.getBoundingClientRect().toJSON(),fitted};
                }"""),"errors",errors,flush=True)
                raise
            edges=page.evaluate("""() => {
                const v=document.querySelector('#viewport'),p=document.querySelector('#paper');
                const r=v.getBoundingClientRect(),x=r.left+v.clientLeft,y=r.top+v.clientTop;
                const oldX=v.scrollLeft,oldY=v.scrollTop;
                v.scrollLeft=0;v.scrollTop=0;
                const first=p.getBoundingClientRect();
                v.scrollLeft=v.scrollWidth;v.scrollTop=v.scrollHeight;
                const last=p.getBoundingClientRect();
                const result={left:first.left-x,top:first.top-y,
                    right:x+v.clientWidth-last.right,bottom:y+v.clientHeight-last.bottom,
                    clientWidth:v.clientWidth,clientHeight:v.clientHeight,
                    scrollWidth:v.scrollWidth,scrollHeight:v.scrollHeight};
                v.scrollLeft=oldX;v.scrollTop=oldY;return result;
            }""")
            assert min(edges[k] for k in ("left","right","top","bottom"))>=-1, (engine,width,height,"zoomed edges unreachable",edges)
            page.locator("#next").click()
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 51",timeout=30000)
            page.wait_for_function("""() => {
                const v=document.querySelector('#viewport'),p=document.querySelector('#paper'),r=v.getBoundingClientRect(),b=p.getBoundingClientRect();
                return Math.abs(b.left+b.width/2-r.left-v.clientWidth/2)<4;
            }""")
            page.locator("#prev").click()
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 50",timeout=30000)
            zoom_click(page, "#fit")
            page.wait_for_function("()=>Math.abs(zoom-1)<0.01")
            assert centered(), (engine,width,height,"fit not centered")
            page.locator("#mark").click()
            expect(page.locator("#mark")).to_have_text("★")
            page.locator("#toc").click()
            page.locator("#tabToc").click()
            page.locator("#tocCollapse").click()
            expect(page.locator(".toc-tree")).to_be_visible(timeout=10000)
            roots=page.locator(".toc-node").count()
            assert 1<roots<1810, (engine,width,height,roots,page.evaluate("m.toc.slice(0,5)"))
            toggle=page.locator(".toc-toggle").first
            expect(toggle).to_have_attribute("aria-expanded","false")
            toggle.click()
            assert page.locator(".toc-node").count()>roots
            expect(page.locator(".toc-toggle").first).to_have_attribute("aria-expanded","true")
            page.locator("#tocLocate").click()
            expect(page.locator("#tocLocation")).to_contain_text("50")
            expect(page.locator('[data-current="true"]')).to_be_visible()
            title=page.locator('[data-current="true"] .toc-go-title').inner_text()
            page.locator("#search").fill(title)
            expect(page.locator(".toc-tree")).to_contain_text(title)
            assert page.locator(".toc-node").count()<=100
            page.locator("#search").fill("")
            page.locator("#tocCollapse").click()
            assert page.locator(".toc-node").count()==roots
            page.locator("#tabMarks").click()
            expect(page.locator("#entries")).to_contain_text("50")
            page.locator("#close").click()
            page.locator("#full").click()
            expect(page.locator("header")).to_be_hidden()
            page.locator("#exitRead").click()
            expect(page.locator("header")).to_be_visible()
            page.locator("#quickSearch").click()
            expect(page.locator("#tabSearch")).to_have_attribute("aria-pressed","true")
            page.locator("#search").fill("остеосинтез")
            page.locator("#submitSearch").click()
            expect(page.locator("#note")).to_contain_text("Знайдено сторінок:",timeout=60000)
            assert page.locator("#entries button").count()>0
            page.locator("#close").click()
            page.locator("#page").fill("3")
            page.locator("#page").press("Enter")
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 3",timeout=30000)
            link=page.locator('#links a[href="#p=2"]').first
            expect(link).to_be_visible(timeout=30000)
            link.click()
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 2",timeout=30000)
            page.locator("#toc").click();page.locator("#backJump").click()
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 3",timeout=30000)
            page.reload()
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 3",timeout=30000)
            expect(page.locator("#pageSurface")).to_be_visible(timeout=30000)
            expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
            assert not errors,errors
            print(f"PASS {engine} {width}x{height}",flush=True)
            ctx.close()
        # Exercise the actual shared touch recognizer, independently of browser-specific Touch constructors.
        ctx=browser.new_context(viewport={"width":390,"height":844},has_touch=True,reduced_motion="reduce")
        page=ctx.new_page()
        page.goto(url+"#p=49")
        expect(page.locator("#pageSurface")).to_be_visible(timeout=30000)
        expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
        def touch(kind, points, changed=None):
            page.locator("#pageSurface").evaluate("""(el,p)=>{
                const e=new Event(p.kind,{bubbles:true,cancelable:true});
                const map=a=>a.map(([x,y])=>({clientX:x,clientY:y}));
                Object.defineProperties(e,{touches:{value:map(p.points)},changedTouches:{value:map(p.changed)}});
                el.dispatchEvent(e);
            }""",{"kind":kind,"points":points,"changed":changed if changed is not None else points})
        touch("touchstart",[[300,300]])
        touch("touchmove",[[160,303]])
        touch("touchend",[],[[100,303]])
        expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 50",timeout=30000)
        expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
        expect(page.locator("#pageSurface")).to_be_visible(timeout=30000)
        before=page.locator("#sheet").bounding_box()["width"]
        touch("touchstart",[[130,300],[220,300]])
        touch("touchmove",[[75,300],[275,300]])
        touch("touchend",[],[[75,300],[275,300]])
        try:
            page.wait_for_function("w=>document.querySelector('#sheet').getBoundingClientRect().width>w*1.4",arg=before,timeout=5000)
        except Exception:
            print("PINCH DIAGNOSTIC",page.evaluate("""() => ({
                zoom:typeof zoom==='undefined'?null:zoom,
                fitMode:typeof fitMode==='undefined'?null:fitMode,
                width:document.querySelector('#sheet').getBoundingClientRect().width,
                paper:document.querySelector('#paper').getBoundingClientRect().width,
                busy:document.querySelector('#viewport').getAttribute('aria-busy')
            })"""),"before",before,flush=True)
            raise
        print(f"PASS {engine} pinch",flush=True)
        # A pan must move the enlarged page, not turn it.
        old=page.locator("#viewport").evaluate("e=>e.scrollLeft")
        touch("touchstart",[[270,320]])
        touch("touchmove",[[150,320]])
        touch("touchend",[],[[150,320]])
        assert page.locator("#viewport").evaluate("e=>e.scrollLeft")>=old
        expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 50")
        zoom_click(page, "#fit")
        page.wait_for_function("()=>Math.abs(zoom-1)<0.01",timeout=5000)
        # Flush geometry after the toolbar reset before recording the baseline.
        page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        before=page.locator("#sheet").bounding_box()["width"]
        # Both taps occur on the actual visible canvas, with a realistic interval.
        trace=page.locator("#pageSurface").evaluate("""async el=>{
            const r=el.getBoundingClientRect();
            const pt={clientX:r.left+Math.min(100,r.width/2),clientY:r.top+Math.min(100,r.height/2)};
            const trace=[];
            for(let i=0;i<2;i++){
                for(const kind of ['touchstart','touchend']){
                    const e=new Event(kind,{bubbles:true,cancelable:true});
                    Object.defineProperties(e,{touches:{value:kind==='touchstart'?[pt]:[]},changedTouches:{value:[pt]}});
                    el.dispatchEvent(e);
                    trace.push({kind,zoom,width:el.getBoundingClientRect().width,canceled:e.defaultPrevented});
                }
                if(i===0)await new Promise(r=>setTimeout(r,80));
            }
            return trace;
        }""")
        try:
            page.wait_for_function("w=>document.querySelector('#sheet').getBoundingClientRect().width>w*1.4",arg=before,timeout=5000)
        except Exception:
            print("DOUBLE TAP DIAGNOSTIC",trace,"before",before, page.evaluate("()=>({zoom,fitMode,width:document.querySelector('#sheet').getBoundingClientRect().width})"),flush=True)
            raise
        print(f"PASS {engine} double tap",flush=True)
        ctx.close()
        print(f"PASS {engine} gesture recognizer",flush=True)
        browser.close()
finally:
    proc.terminate();proc.wait(timeout=10)
