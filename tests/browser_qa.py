"""End-to-end Chromium QA against real loopback server/temporary SQLite."""
import argparse, os, sys, tempfile, threading, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from server import make_server

def main(capture=False):
    shots=ROOT/'screenshots';shots.mkdir(exist_ok=True)
    labels=[];contrasts=[];errors=[];external=[]
    def check(label,ok=True):
        assert ok,label
        labels.append(label);print('PASS:',label,flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        server=make_server(Path(tmp)/'qa.db',port=0,quiet=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base='http://127.0.0.1:'+str(server.server_port)
        try:
            with sync_playwright() as p:
                binary=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') or shutil.which('google-chrome') or None
                browser=p.chromium.launch(executable_path=binary,args=['--no-sandbox','--disable-dev-shm-usage'])
                def page(width=1440,height=1040,mobile=False):
                    q=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
                    q.on('pageerror',lambda e:errors.append(str(e)))
                    q.on('request',lambda r:external.append(r.url) if not r.url.startswith(base+'/') else None)
                    q.goto(base);q.wait_for_load_state('networkidle');expect(q.locator('.product')).to_have_count(8)
                    return q
                def shot(q,name,full=False):
                    if capture:q.screenshot(path=str(shots/(name+'.png')),full_page=full,animations='disabled')
                def contrast(q,selector,label,pseudo=None):
                    target=q.locator(selector).first;expect(target).to_be_visible()
                    res=target.evaluate("""(el,pseudo)=>{
                     const rgb=s=>s.match(/[0-9.]+/g).map(Number);
                     const mix=(a,b)=>a.slice(0,3).map((c,i)=>c*(a[3]??1)+b[i]*(1-(a[3]??1)));
                     const chain=[];for(let n=el;n;n=n.parentElement)chain.unshift(n);
                     let bg=[255,255,255];for(const n of chain)bg=mix(rgb(getComputedStyle(n).backgroundColor),bg);
                     const fg=mix(rgb(getComputedStyle(el,pseudo).color),bg);
                     const L=c=>c.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0);
                     const a=L(fg),b=L(bg);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
                    }""",pseudo)
                    assert res>=4.5,(label,res)
                    contrasts.append(res);print(f'CONTRAST {label}: {res:.2f}:1',flush=True)
                def catalog_contrast(q,device):
                    for sel,label in [('.hero-kicker','hero eyebrow'),('.campaign p','hero copy'),('.hero-cta','hero CTA'),('.photo-index span','photo caption'),('.studio-strip span','studio label'),('.studio-strip p','studio copy'),('.catalog-intro .eyebrow','catalog eyebrow'),('.catalog-description','catalog copy'),('#resultCount','result count'),('.category.active','selected filter'),('.category:not(.active)','filter'),('.stock-filter','stock filter'),('.product-category','product category'),('.detail-link','detail link'),('.badge:not(.sold)','badge'),('.badge.sold','sold badge'),('footer p','footer')]:contrast(q,sel,device+' '+label)
                    contrast(q,'#search',device+' placeholder','::placeholder')
                q=page()
                check('8 catalog objects rendered from actual API')
                check('Desktop no overflow',q.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                check('All current art assets loaded',q.evaluate('Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0)'))
                check('All 17 original 3D renders decode in Chromium',q.evaluate("""async()=>{const {photoAssets}=await import('/assets/manifest.js');return photoAssets.length===17&&(await Promise.all(photoAssets.map(name=>new Promise(resolve=>{const i=new Image();i.onload=()=>resolve(i.naturalWidth>0);i.onerror=()=>resolve(false);i.src='/assets/'+name;})))).every(Boolean)}"""))

                catalog_contrast(q,'Desktop');check('Desktop sampled text contrast >= 4.5')
                shot(q,'Stillwork-V3-Desktop',True);shot(q,'Stillwork-V3-Hero')
                q.get_by_role('button',name='Lighting',exact=True).click();expect(q.locator('.product')).to_have_count(1);check('Category filter')
                q.locator('#resetFilters').click();expect(q.locator('.product')).to_have_count(8)
                q.locator('#search').fill('terracotta');expect(q.locator('.product')).to_have_count(1);check('Search variant')
                q.locator('#search').fill('nothing-match');expect(q.locator('#emptyProducts')).to_be_visible();check('No result state');q.locator('#emptyReset').click()
                q.locator('#stockOnly').check();expect(q.locator('.product')).to_have_count(7);check('In-stock filter');q.locator('#stockOnly').uncheck()
                q.locator('#sort').select_option('price-asc');expect(q.locator('.product h3').first).to_have_text('Pebble Cable Rest');q.locator('#sort').select_option('price-desc');expect(q.locator('.product h3').first).to_have_text('Arc Task Lamp');q.locator('#sort').select_option('featured');check('Both price sorts')
                cup=q.get_by_role('button',name='View Orbit Pen Cup',exact=True);cup.click();q.get_by_role('button',name='Terracotta Sold out').click();expect(q.locator('#addToBag')).to_be_disabled();contrast(q,'.sold-label','Sold finish');contrast(q,'.stock-message.sold','Sold stock state');q.keyboard.press('Escape');expect(cup).to_be_focused();check('Sold variant cannot add; Escape returns opener')
                lamp=q.get_by_role('button',name='View Arc Task Lamp',exact=True);lamp.focus();q.keyboard.press('Enter');expect(q.locator('#productDialog .icon-close')).to_be_focused()
                for expected in ('variant-sage','variant-ink','detail-plus'):
                    q.keyboard.press('Tab');expect(q.locator('[data-focus="'+expected+'"]')).to_be_focused()
                for _ in range(3):q.keyboard.press('Enter')
                expect(q.locator('#detailQty')).to_have_text('4');expect(q.locator('#detailPlus')).to_be_disabled();expect(q.locator('#detailMinus')).to_be_focused();check('Product keyboard bound switches to enabled minus')
                for _ in range(3):q.keyboard.press('Enter')
                expect(q.locator('#detailQty')).to_have_text('1');expect(q.locator('#detailPlus')).to_be_focused();check('Product keyboard floor switches to enabled plus')
                for sel in ('.detail-copy .eyebrow','.description','.stock-message','.detail-footer-note','.variant-btn.selected'):contrast(q,sel,sel)
                shot(q,'Stillwork-V3-Product')
                q.keyboard.press('Tab');expect(q.locator('#addToBag')).to_be_focused();q.keyboard.press('Enter')
                expect(q.locator('#cartDialog .icon-close')).to_be_focused();expect(q.locator('#cartTotal')).to_have_text('$104.95');check('Exact cart subtotal/shipping')
                minus=q.get_by_role('button',name='Decrease Arc Task Lamp Sage quantity');plus=q.get_by_role('button',name='Increase Arc Task Lamp Sage quantity')
                q.keyboard.press('Tab');expect(minus).to_be_focused();q.keyboard.press('Tab');expect(plus).to_be_focused()
                for _ in range(3):q.keyboard.press('Enter')
                expect(plus).to_be_disabled();expect(minus).to_be_focused();expect(q.locator('#cartTotal')).to_have_text('$384.00');check('Cart keyboard ceiling, exact free shipping')
                for _ in range(4):q.keyboard.press('Enter')
                expect(q.get_by_role('button',name='Continue browsing')).to_be_focused();check('Final decrement preserves focus');shot(q,'Stillwork-V3-Keyboard-Empty')
                q.keyboard.press('Enter');expect(lamp).to_be_focused();check('Continue browsing restores product trigger')
                q.keyboard.press('Enter');q.locator('#addToBag').click();q.keyboard.press('Escape')
                tempmat=q.get_by_role('button',name='View Settle Desk Mat',exact=True);tempmat.click();q.locator('#addToBag').click()
                q.get_by_role('button',name='Remove Arc Task Lamp, Sage').focus();q.keyboard.press('Enter');expect(q.get_by_role('button',name='Decrease Settle Desk Mat Sand quantity')).to_be_focused();check('Removing one of multiple lines focuses remaining enabled control')
                q.get_by_role('button',name='Remove Settle Desk Mat, Sand').focus();q.keyboard.press('Enter');expect(q.get_by_role('button',name='Continue browsing')).to_be_focused();q.keyboard.press('Escape');expect(tempmat).to_be_focused();check('Final remove and Escape retain original focus')
                lamp.focus()
                q.keyboard.press('Enter');q.locator('#addToBag').click();q.keyboard.press('Escape')
                mat=q.get_by_role('button',name='View Settle Desk Mat',exact=True);mat.click();q.locator('#addToBag').click()
                expect(q.locator('#cartTotal')).to_have_text('$138.00');check('Two products and exact threshold')
                for sel in ('.drawer-header .eyebrow','.cart-item p','.cart-max-note','.remove-btn','.shipping-hint','.muted-small'):contrast(q,sel,sel)
                shot(q,'Stillwork-V3-Cart')
                q.keyboard.press('Escape');q.reload();q.wait_for_load_state('networkidle');expect(q.locator('#cartCount')).to_have_text('2');q.locator('#cartButton').click();expect(q.locator('#cartTotal')).to_have_text('$138.00');check('Cart persists after reload')
                q.locator('#previewCheckout').click();expect(q.locator('#checkoutTotal')).to_have_text('$138.00');expect(q.locator('#placeOrder')).to_be_disabled();check('Confirmation explicitly required')
                check('No PII/payment fields',q.locator('#checkoutDialog input:not([type=checkbox]),#checkoutDialog form').count()==0)
                contrast(q,'.checkout-banner','Order notice');contrast(q,'.confirm-order','Confirmation statement')
                shot(q,'Stillwork-V3-Checkout')
                q.locator('#confirmOrder').check();q.locator('#placeOrder').click();expect(q.locator('#receiptTitle')).to_have_text('Demo order recorded.');expect(q.locator('#receiptTotal')).to_have_text('$138.00')
                receipt=q.locator('.receipt-id').inner_text();check('Actually saved local order receipt')
                shot(q,'Stillwork-V3-Order')
                catalog=q.request.get(base+'/api/catalog').json();lampstock=next(v['stock'] for p in catalog['products'] if p['id']=='arc-lamp' for v in p['variants'] if v['id']=='sage');check('Server stock deducted once',lampstock==3)
                check('Order persisted in actual server',len(q.request.get(base+'/api/orders').json()['orders'])==1)
                q.locator('#receiptDialog .icon-close').click();expect(q.locator('#cartCount')).to_have_text('0');expect(q.locator('#cartButton')).to_be_focused();check('Successful order clears bag and restores meaningful focus')
                # Attempt an order based on stale inventory from another active tab.
                stale=page();stale.get_by_role('button',name='View Arc Task Lamp',exact=True).click();stale.locator('#detailPlus').click();stale.locator('#detailPlus').click();stale.locator('#addToBag').click()
                second=q.request.post(base+'/api/orders',data={'key':'qa-concurrent-order-1','items':[{'productId':'arc-lamp','variantId':'sage','quantity':2}],'confirmed':True})
                assert second.status==201
                stale.locator('#previewCheckout').click();stale.locator('#confirmOrder').check();stale.locator('#placeOrder').click();expect(stale.locator('#orderAlert')).to_contain_text('stock');check('Stale-stock checkout rejected; no oversell')
                check('No additional order on conflict',len(q.request.get(base+'/api/orders').json()['orders'])==2)
                stale.close()
                q.goto(base+'/ops.html');q.wait_for_load_state('networkidle');expect(q.locator('#metricOrders')).to_have_text('2')
                check('Ops console shows persisted orders')
                shot(q,'Stillwork-V3-Operations',True)
                q.get_by_role('button',name='Start packing '+receipt).click();expect(q.locator('#opsAlert')).to_contain_text('packing');q.get_by_role('button',name='Mark completed '+receipt).click();expect(q.locator('#opsAlert')).to_contain_text('completed');check('Ops lifecycle actually updates server')
                q.locator('#statusFilter').select_option('completed');expect(q.locator('.order-card')).to_have_count(1);check('Ops status filter')
                for sel in ('.ops-title .eyebrow','.metrics-grid span','.metrics-grid small','.status-pill','.stock-table td'):contrast(q,sel,'Operations '+sel)
                # Real lost response after server commits: the same persisted key
                # retrieves the existing result, not a duplicate order.
                retry=page();retry.get_by_role('button',name='View Ridge Catchall',exact=True).click();retry.locator('#addToBag').click();retry.locator('#previewCheckout').click();retry.locator('#confirmOrder').check()
                def drop_response(route):
                    if route.request.method=='POST':
                        done=route.fetch();assert done.status==201
                        route.abort()
                    else:route.continue_()
                retry.route('**/api/orders',drop_response)
                retry.locator('#placeOrder').click();expect(retry.locator('#orderAlert')).to_be_visible();expect(retry.locator('#placeOrder')).to_have_text('Retry same demo order');check('Lost-response attempt retained for safe retry')
                retry.unroute('**/api/orders',drop_response)
                retry.locator('#placeOrder').click();expect(retry.locator('#receiptTitle')).to_have_text('Demo order recorded.');expect(retry.locator('#receiptBody')).to_contain_text('no duplicate created')
                check('Idempotent UI retry recovers existing receipt',len(retry.request.get(base+'/api/orders').json()['orders'])==3)
                retry.close()
                # Mobile separate context; use unaffected product.
                m=page(390,844,True);check('Mobile no overflow',m.evaluate('document.documentElement.scrollWidth<=innerWidth'));catalog_contrast(m,'Mobile');check('Mobile sampled text contrast >=4.5')
                shot(m,'Stillwork-V3-Mobile',True)
                m.get_by_role('button',name='View Orbit Pen Cup',exact=True).click();check('Mobile dialog contained',m.evaluate("document.querySelector('#productDialog').getBoundingClientRect().right<=innerWidth"))
                m.locator('#addToBag').click();expect(m.locator('#cartTotal')).to_have_text('$36.95');shot(m,'Stillwork-V3-Mobile-Cart');check('Mobile exact cart')
                m.get_by_role('button',name='Decrease Orbit Pen Cup Chalk quantity').focus();m.keyboard.press('Enter');expect(m.get_by_role('button',name='Continue browsing')).to_be_focused();check('Mobile empty-cart focus')
                m.keyboard.press('Escape');expect(m.get_by_role('button',name='View Orbit Pen Cup',exact=True)).to_be_focused()
                check('No browser JS errors',not errors);check('No external requests',not external)
                browser.close()
        finally:server.shutdown();server.server_close();thread.join(timeout=5)
    print(f'{len(labels)} actual Chromium checks passed; {len(contrasts)} contrast samples >=4.5:1 (minimum {min(contrasts):.2f}:1).',flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--capture',action='store_true');main(parser.parse_args().capture)
