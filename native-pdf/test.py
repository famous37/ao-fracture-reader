"""Test actual PDF.js rendering, text, zoom, settings and bookmarks across browser engines."""
import sys, subprocess, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(sys.argv[1]).resolve()
server=subprocess.Popen([sys.executable,"-m","http.server","8765","--bind","127.0.0.1","--directory",str(root)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8765/",timeout=1).close()
            break
        except OSError:time.sleep(.2)
    else:raise RuntimeError("Server unavailable")
    with sync_playwright() as p:
        engine=sys.argv[2]
        browser=getattr(p,engine).launch()
        for width,height in [(390,844),(1440,900)]:
            ctx=browser.new_context(viewport={"width":width,"height":height},has_touch=width<600,reduced_motion="reduce")
            page=ctx.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto("http://127.0.0.1:8765/",wait_until="domcontentloaded")
            page.wait_for_function("()=>window.PDFViewerApplication?.pdfDocument?.numPages===1062",timeout=180000)
            page.wait_for_function("()=>document.querySelector('.page[data-page-number=\"1\"] canvas')?.width>0",timeout=180000)
            assert page.evaluate("""async()=>{const p=await PDFViewerApplication.pdfDocument.getPage(49);const t=await p.getTextContent();return t.items.some(i=>i.str&&i.str.trim().length>0)}""")
            page.evaluate("()=>{PDFViewerApplication.page=909}")
            page.wait_for_function("()=>document.querySelector('.page[data-page-number=\"909\"] canvas')?.width>0",timeout=180000)
            before=page.evaluate("()=>PDFViewerApplication.pdfViewer.currentScale")
            page.evaluate("()=>{PDFViewerApplication.pdfViewer.currentScale=PDFViewerApplication.pdfViewer.currentScale*1.25}")
            page.wait_for_function("b=>PDFViewerApplication.pdfViewer.currentScale>b*1.1",arg=before)
            page.locator("#aoSettingsButton").click()
            page.locator('[data-preset="text"]').click()
            expect(page.locator("#ao-value-contrast")).to_have_text("115%")
            expect(page.locator("#ao-value-sharpness")).to_have_text("20%")
            assert page.evaluate("getComputedStyle(document.querySelector('.page[data-page-number=\"909\"] canvas')).filter.includes('aoNativeSharpen')")
            page.locator("#aoMark").click()
            expect(page.locator("#aoBookmarks")).to_contain_text("909")
            page.locator("#aoReset").click()
            expect(page.locator("#ao-value-sharpness")).to_have_text("0%")
            page.locator("#aoClose").click()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors,errors
            print(f"PASS {engine} {width}x{height}",flush=True)
            ctx.close()
        browser.close()
finally:
    server.terminate();server.wait(timeout=10)
