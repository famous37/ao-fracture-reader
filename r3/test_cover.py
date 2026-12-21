"""Verify the exact assets rendered by both routes, including on Pages."""
import hashlib
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/') + '/'
cases = [
    ('', 'native/blocks-r3/0001.pdf', '4832b3de1a509d201b99873d0c55039239c12dbff1f10d62792479f5beb78ac0'),
    ('classic.html', 'pages/00001.webp', '88b696a249ac338e4d2fedda17b6746eb4d3b35fb71291bac17cf39128268a7d'),
]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=sys.argv[2] if len(sys.argv)>2 else None)
    for route, path, expected in cases:
        page = browser.new_page(viewport={'width':430,'height':900},device_scale_factor=2)
        with page.expect_response(lambda r: r.url.split('?')[0]==base+path, timeout=40000) as response:
            page.goto(base+route+'?v=7.2.2#p=1&r=3')
        assert hashlib.sha256(response.value.body()).hexdigest()==expected
        page.wait_for_selector('#viewport:not([aria-busy]) #paper.surface-ready #pageSurface')
        assert page.locator('#page').input_value()=='1'
        assert '1076' in page.inner_text('#total')
        if route:
            assert page.locator('#pageSurface').evaluate('c=>c.width')==2979
        page.keyboard.press('+')
        page.keyboard.press('+')
        page.wait_for_function("document.querySelector('#pageSurface').getBoundingClientRect().width>500")
        print(route or 'native','verified cover, zoom and SHA-256',flush=True)
        page.close()
    browser.close()
