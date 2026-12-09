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
        browser=p.chromium.launch()
        for width,height in [(320,640),(360,800),(390,844),(800,360),(768,1024),(1440,900)]:
            ctx=browser.new_context(viewport={"width":width,"height":height},is_mobile=False)
            page=ctx.new_page();errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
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
            page.locator("#next").click()
            expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 50",timeout=30000)
            expect(page.locator("#paper")).to_be_visible()
            before=page.locator("#sheet").bounding_box()["width"]
            page.locator("#plus").click()
            assert page.locator("#sheet").bounding_box()["width"]>before
            expect(page.locator("#pageSurface")).to_be_visible()
            page.locator("#fit").click()
            page.locator("#mark").click()
            expect(page.locator("#mark")).to_have_text("★")
            page.locator("#toc").click()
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
            page.reload();expect(page.locator("#sheet")).to_have_attribute("alt","Сторінка 3",timeout=30000)
            assert not errors,errors
            print(f"PASS {width}x{height}",flush=True)
            ctx.close()
        browser.close()
finally:
    proc.terminate();proc.wait(timeout=10)
