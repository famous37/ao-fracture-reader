from playwright.sync_api import sync_playwright
import sys
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=sys.argv[2] if len(sys.argv)>2 else None,args=['--no-sandbox'])
    for route in ('','classic.html'):
        page=browser.new_page()
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.set_default_timeout(12000)
        page.goto(sys.argv[1].rstrip('/')+'/'+route+'#s=507')
        page.wait_for_selector('#links a[href^="#p=542"]')
        page.click('#links a[href^="#p=542"]')
        page.wait_for_selector('#returnPage:visible')
        for w,h in [(320,640),(360,740),(390,844),(430,900),(600,800),(601,810),(768,1024),(844,390),(1024,768),(1280,844)]:
            page.set_viewport_size(dict(width=w,height=h))
            page.wait_for_timeout(100)
            assert page.is_visible('#rail')==(w>=1000)
            assert page.is_visible('#zoomControls')==(w>600)
            assert page.is_visible('#returnPage')
            assert page.inner_text('#printed')=='с. 508'
            overflow=page.evaluate("""()=>[...document.querySelectorAll('header,footer,.toolbar,.nav-group,.count,#book')].filter(x=>x.scrollWidth>x.clientWidth+2).map(x=>[x.className,x.scrollWidth,x.clientWidth])""")
            assert not overflow,(w,overflow)
        page.click('#returnPage')
        page.wait_for_selector('#links a[href^="#p=542"]')
        assert page.inner_text('#printed')=='с. 507'
        page.click('#fold')
        page.click('#expandRail')
        page.click('#mark')
        page.click('#allMarks')
        assert '5.1' in page.inner_text('#entries')
        page.click('#close')
        page.click('#themeTop')
        assert page.locator('body.dark').count()==1
        page.click('#full')
        assert not page.is_visible('#rail') and not page.is_visible('footer')
        page.click('#exitRead')
        page.click('#viewSettingsOpen')
        page.click('[data-preset=warm]')
        page.click('#resetDisplay')
        page.click('#viewSettingsClose')
        page.click('#parts button:last-child')
        page.wait_for_function("document.querySelector('#page').value==='1051'")
        assert not errors,errors
        page.close()
        print(route or 'native','desk passed',flush=True)
    browser.close()
