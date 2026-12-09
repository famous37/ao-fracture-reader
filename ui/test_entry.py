"""Verify the entry point in a sandboxed iframe, with no visible intermediate links."""
import sys,subprocess,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
root=Path(sys.argv[1]).resolve()
server=subprocess.Popen([sys.executable,"-m","http.server","8767","--bind","127.0.0.1","--directory",str(root)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:urllib.request.urlopen("http://127.0.0.1:8767/",timeout=1).close();break
        except OSError:time.sleep(.2)
    else:raise RuntimeError("entry server unavailable")
    with sync_playwright() as pw:
        for name in ("chromium","firefox","webkit"):
            browser=getattr(pw,name).launch()
            ctx=browser.new_context(viewport={"width":390,"height":844},has_touch=True)
            page=ctx.new_page()
            # Serve a test host at the same origin; load the actual assembled reader.
            page.route("**/entry-test-host",lambda route:route.fulfill(status=200,content_type="text/html",body='<iframe title="AO" sandbox="allow-scripts allow-same-origin" src="/?v=entry#p=50" style="width:100%;height:700px"></iframe>'))
            page.goto("http://127.0.0.1:8767/entry-test-host")
            frame=page.frame_locator("iframe")
            expect(frame.locator("#pageSurface")).to_have_attribute("data-pdf-page","50",timeout=120000)
            expect(frame.locator("#viewport")).not_to_have_attribute("aria-busy","true")
            assert page.frames[-1].url.endswith("/native/index.html?v=6.3.0#p=50"),page.frames[-1].url
            ctx.close()
            ctx=browser.new_context(viewport={"width":390,"height":844},java_script_enabled=False)
            page=ctx.new_page();page.goto("http://127.0.0.1:8767/")
            expect(page.locator(".fallback")).to_be_visible()
            assert page.locator("noscript a").count()==2
            ctx.close();browser.close()
            print("PASS public entry",name,flush=True)
finally:server.terminate();server.wait(timeout=10)
