"""Real browser touch input and layout regressions for both reader surfaces."""
from playwright.sync_api import sync_playwright
import sys
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=sys.argv[2] if len(sys.argv)>2 else None,args=['--no-sandbox'])
    for route in ('','classic.html'):
        for width in (390,430):
            p=browser.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,
                    reduced_motion='reduce' if width==430 else 'no-preference',
                    color_scheme='dark' if width==430 else 'light')
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.set_default_timeout(12000)
            c=p.context.new_cdp_session(p)
            def touch(kind,*points):
                c.send('Input.dispatchTouchEvent',dict(type='touch'+kind,touchPoints=[dict(x=x,y=y,id=i) for i,(x,y) in enumerate(points)]))
            def drag(x,y,dx,dy):
                touch('Start',(x,y))
                for i in range(1,7):touch('Move',(x+dx*i/6,y+dy*i/6))
                touch('End')
            def wait(n):
                p.wait_for_function(f"document.querySelector('#page').value==='{n}' && !document.querySelector('#viewport').hasAttribute('aria-busy') && document.querySelector('#paper.surface-ready')")
                p.wait_for_timeout(300)
            def bars(visible):
                p.wait_for_function("['header','footer'].every(s=>+getComputedStyle(document.querySelector(s)).opacity==="+str(int(visible))+")",timeout=2600)
            p.goto(sys.argv[1].rstrip('/')+'/'+route+'#s=507')
            wait(541)
            before=p.locator('#paper').bounding_box()
            tap=lambda:p.touchscreen.tap(158,450)
            tap();bars(False)
            assert p.locator('#paper').bounding_box()==before
            tap();bars(True)
            drag(260,460,-22,3);wait(541)
            drag(280,440,-185,5);wait(542);bars(False)
            drag(80,420,186,2);wait(541)
            tap();tap();p.wait_for_timeout(310)
            assert p.locator('#paper').bounding_box()['width']>width*1.8
            drag(250,420,-145,-130);wait(541)
            assert p.locator('#viewport').evaluate('(v)=>v.scrollLeft>0&&v.scrollTop>0')
            tap();tap();p.wait_for_timeout(320)
            assert p.locator('#paper').bounding_box()['width']<=width
            touch('Start',(140,440),(240,440))
            for i in range(1,6):touch('Move',(140-12*i,440),(240+12*i,440))
            touch('End')
            wait(541)
            assert p.locator('#paper').bounding_box()['width']>width*1.9
            tap();bars(True)
            p.set_viewport_size(dict(width=844,height=width))
            p.wait_for_timeout(350)
            assert p.locator('footer').bounding_box()['width']<=844
            assert not errors,errors
            print(route or 'native',width,'gestures passed',flush=True)
            p.close()
    browser.close()
