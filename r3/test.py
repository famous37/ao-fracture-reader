from playwright.sync_api import sync_playwright
import sys
base=sys.argv[1].rstrip('/')+'/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=sys.argv[2] if len(sys.argv)>2 else None,args=['--no-sandbox'])
 for route in ('','classic.html'):
  for w in (390,430,1280):
   p=b.new_page(viewport={'width':w,'height':860})
   p.set_default_timeout(9000)
   p.on('pageerror',lambda e:print(str(e)[:200]))
   p.on('response',lambda r:print(r.status,r.url) if r.status>=400 else None)
   p.add_init_script("localStorage.setItem('ao-fracture-reader:v1:marks','[519]')")
   p.goto(base+route+'#p=519')
   def check(n,label):
    p.wait_for_selector('#paper.surface-ready #pageSurface'+('' if route else f'[data-pdf-page="{n}"]'))
    p.wait_for_function(f"document.querySelector('#page').value==='{n}' && !document.querySelector('#viewport').hasAttribute('aria-busy')")
    assert p.inner_text('#printed')=='с. '+label and '1076' in p.inner_text('#total')
   check(527,'493')
   assert p.get_attribute('#mark','aria-pressed')=='true'
   p.click('#quickSearch')
   p.fill('#search','с. 507')
   p.press('#search','Enter')
   p.click('#entries button')
   check(541,'507')
   for dest,label in [(542,'508'),(529,'495')]:
    p.click(f'#links a[href^="#p={dest}"]')
    check(dest,label)
    p.click('#toc')
    p.click('#backJump')
    check(541,'507')
   p.click('#quickSearch')
   p.fill('#search','Коригувальні остеотомії')
   p.press('#search','Enter')
   p.get_by_text('507',exact=True).first.wait_for()
   print(route or 'native',w,'PASS',flush=True)
   p.close()
 b.close()
