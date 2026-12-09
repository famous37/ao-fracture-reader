"""Verify lazy native PDF rendering, zoom fidelity, and preservation of the stable reader."""
import sys,subprocess,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
root=Path(sys.argv[1]).resolve()
server=subprocess.Popen([sys.executable,"-m","http.server","8766","--bind","127.0.0.1","--directory",str(root)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:urllib.request.urlopen("http://127.0.0.1:8766/",timeout=1).close();break
        except OSError:time.sleep(.2)
    else:raise RuntimeError("server unavailable")
    with sync_playwright() as p:
        engine=sys.argv[2]
        browser=getattr(p,engine).launch()
        for width,height in [(390,844),(1440,900)]:
            ctx=browser.new_context(viewport={"width":width,"height":height},has_touch=width<600,reduced_motion="reduce")
            page=ctx.new_page();requests=[];errors=[];diagnostics=[]
            page.on("request",lambda r:requests.append(r.url))
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("console",lambda msg:diagnostics.append(msg.type+": "+msg.text) if msg.type in ("warning","error") else None)
            page.on("requestfailed",lambda req:diagnostics.append("REQUEST FAILED "+req.url+" "+str(req.failure)))
            page.goto("http://127.0.0.1:8766/#p=49")
            expect(page.locator("#pageSurface")).to_have_attribute("data-pdf-page","49",timeout=120000)
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 49",timeout=120000)
            expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
            pdfs=lambda:set(u for u in requests if u.split("?")[0].endswith(".pdf"))
            assert len(pdfs())==1 and all("/chunks/" in u for u in pdfs()),requests
            assert not any(u.split("?")[0].endswith((".webp",".jpg",".jpeg",".png")) for u in requests),requests
            assert page.evaluate("m.pages.length===1062&&m.toc.length===1810")
            # Browser UI copy/save/print deterrents do not interfere with navigation.
            for key in ("s","p","c","x","a"):
                assert page.evaluate("""k=>!document.querySelector('#pageSurface').dispatchEvent(new KeyboardEvent('keydown',{key:k,ctrlKey:true,bubbles:true,cancelable:true}))""",key)
            page.emulate_media(media="print")
            expect(page.locator("#book")).to_be_hidden()
            page.emulate_media(media="screen")
            expect(page.locator("#book")).to_be_visible()
            assert not page.locator('a[download],#downloadButton,#printButton').count()
            initial=page.locator("#pageSurface").evaluate("e=>e.width")
            if not page.locator("#plus").is_visible():
                page.locator("#viewSettingsOpen").click();page.locator("#plus").click();page.locator("#viewSettingsClose").click()
            else:page.locator("#plus").click()
            page.wait_for_function("w=>document.querySelector('#pageSurface').width>w*1.1",arg=initial,timeout=30000)
            page.locator("#page").fill("909");page.locator("#page").press("Enter")
            expect(page.locator("#pageSurface")).to_have_attribute("data-pdf-page","909",timeout=120000)
            assert len(pdfs())==2,requests
            expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
            page.goto("http://127.0.0.1:8766/web/viewer.html?file=../book.pdf#page=50")
            page.wait_for_url("**/index.html?v=6.3.0#p=50",timeout=30000)
            try:
                expect(page.locator("#pageSurface")).to_have_attribute("data-pdf-page","50",timeout=120000)
            except Exception:
                print("REDIRECT DIAGNOSTICS",engine,width,height,diagnostics,errors,page.locator("#status").text_content(),page.evaluate("""() => ({href:location.href,ready:document.readyState,hasNative:!!window.aoNative,show:typeof show==='function'?String(show).slice(0,300):null,scripts:[...document.scripts].map(s=>s.src),page:typeof n==='undefined'?null:n})"""),requests[-20:],flush=True)
                raise
            assert not any(u.split("?")[0].endswith("/book.pdf") for u in requests),requests
            # Reload the exact page that failed in the full Firefox UI suite.
            page.locator("#page").fill("3")
            page.locator("#page").press("Enter")
            expect(page.locator("#pageSurface")).to_have_attribute("data-pdf-page","3",timeout=30000)
            expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
            for attempt in range(3 if engine=="firefox" else 1):
                page.reload()
                try:
                    expect(page.locator("#pageSurface")).to_have_attribute("data-pdf-page","3",timeout=30000)
                    expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 3",timeout=30000)
                    expect(page.locator("#viewport")).not_to_have_attribute("aria-busy","true")
                except Exception:
                    print("RELOAD DIAGNOSTICS",engine,width,height,attempt,diagnostics,errors,page.locator("#status").text_content(),flush=True)
                    raise
            print(f"PASS {engine} {width}x{height}: repeated reload of PDF page 3",flush=True)
            assert not errors,errors
            print(f"PASS {engine} {width}x{height}: lazy chunks, stable TOC and native zoom",flush=True)
            ctx.close()
        browser.close()
finally:
    server.terminate();server.wait(timeout=10)
