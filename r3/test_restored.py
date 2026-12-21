"""Check direct links and rendered content of restored sheets on Pages."""
import sys
from playwright.sync_api import sync_playwright, expect

base = sys.argv[1].rstrip('/') + '/'
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=sys.argv[2] if len(sys.argv)>2 else None)
    for route in ('', 'classic.html'):
        for sheet, label, links in [(441,414,0), (442,415,2), (552,518,7)]:
            page = browser.new_page(viewport={'width':430,'height':920})
            page.goto(f'{base}{route}?v=7.2.2#s={label}')
            surface = page.locator('#viewport:not([aria-busy]) #paper.surface-ready #pageSurface')
            expect(surface).to_be_visible(timeout=35000)
            expect(page.locator('#page')).to_have_value(str(sheet))
            expect(page.locator('#printed')).to_have_text(f'с. {label}')
            expect(page.locator('#total')).to_contain_text('1076')
            expect(page.locator('#links a')).to_have_count(links,timeout=15000)
            ink = surface.evaluate("""c=>{
                const a=document.createElement('canvas');
                a.width=120; a.height=160;
                const ctx=a.getContext('2d');
                ctx.drawImage(c,0,0,120,160);
                return ctx.getImageData(0,0,120,160).data.filter((v,i)=>i%4===0&&v<232).length;
            }""")
            print(route or 'native',sheet,links,ink,flush=True)
            assert ink>1000
            page.close()
    browser.close()
