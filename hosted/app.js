import {hostedApi,session,cartKey,attemptKey as storedAttemptKey} from './hosted-api.js';
import {photoAssets} from './assets/manifest.js';
import {replaceCatalog,products,currency,getProduct,getVariant,imagePath,key,sanitizeCart,quantityFor,setQuantity,add,totals,filteredProducts,FREE_SHIPPING} from './store-core.js';
const $=id=>document.getElementById(id);
const storageKey=cartKey;
const attemptKey=storedAttemptKey;
let online=false,submitting=false;
function readAttempt(){try{const a=JSON.parse(sessionStorage.getItem(attemptKey)||'null');return a&&typeof a.key==='string'&&/^[A-Za-z0-9_-]{8,128}$/.test(a.key)&&Array.isArray(a.items)&&a.items.length>0&&a.items.every(x=>x&&getVariant(getProduct(x.productId),x.variantId)&&Number.isSafeInteger(x.quantity)&&x.quantity>0&&x.quantity<=100)?a:null;}catch{return null;}}
let pending=readAttempt();
function saveAttempt(value){pending=value;try{if(value)sessionStorage.setItem(attemptKey,JSON.stringify(value));else sessionStorage.removeItem(attemptKey);}catch{}}
async function api(path,options={}){return hostedApi(path,options);}
async function refreshCatalog(){const data=await api('/api/catalog');replaceCatalog(data.products);online=true;const prior=JSON.stringify(cart);saveCart();renderCatalog();if(prior!==JSON.stringify(cart))announce('Bag updated to match current local stock.');return data;}
if(photoAssets.includes('hero-v3.jpg'))$('heroImage').src='assets/hero-v3.jpg';
function readCart(){try{return sanitizeCart(JSON.parse(sessionStorage.getItem(storageKey)||'[]'));}catch{return [];}}
let cart=readCart();
let filters={category:'All',query:'',sort:'featured',inStock:false};
let detail=null,detailQty=1,returnFocus=null,toastTimer;
const categoryLabels={All:'All objects'};
function saveCart(){cart=sanitizeCart(cart);try{sessionStorage.setItem(storageKey,JSON.stringify(cart));}catch{}renderCount();}
function renderCount(){$('cartCount').textContent=totals(cart).count;$('cartButton').setAttribute('aria-label',`Open shopping bag, ${totals(cart).count} items`);}
function announce(message){clearTimeout(toastTimer);$('toast').textContent=message;$('toast').classList.add('visible');toastTimer=setTimeout(()=>$('toast').classList.remove('visible'),2600);}
function selectCategory(category){filters.category=category;renderCatalog();}
function reset(){filters={category:'All',query:'',sort:'featured',inStock:false};$('search').value='';$('sort').value='featured';$('stockOnly').checked=false;renderCatalog();}
function renderCatalog(){
 const list=filteredProducts(filters);
 $('resultCount').textContent=`${list.length} ${list.length===1?'object':'objects'}${filters.category!=='All'?' · '+filters.category:''}`;
 $('resetFilters').hidden=filters.category==='All'&&!filters.query&&filters.sort==='featured'&&!filters.inStock;
 $('emptyProducts').hidden=list.length!==0;
 for(const b of document.querySelectorAll('.category')){b.classList.toggle('active',b.dataset.category===filters.category);b.setAttribute('aria-pressed',String(b.dataset.category===filters.category));}
 for(const a of document.querySelectorAll('.main-nav a'))a.classList.toggle('current',(a.dataset.navCategory||'All')===filters.category);
 $('productGrid').innerHTML=list.map(p=>{
  const allSold=p.variants.every(v=>v.stock===0),tag=allSold?'Sold out':p.tag;
  return `<article class="product" data-product="${p.id}"><button class="product-image" data-open="${p.id}" aria-label="View ${p.name}">${tag?`<span class="badge ${allSold?'sold':''}">${tag}</span>`:''}<img src="${imagePath(p)}" alt="Original illustration of ${p.name}, ${p.variants[0].name}" loading="eager"></button><div class="product-meta"><h3><button class="product-title-btn" data-open="${p.id}">${p.name}</button></h3><div class="product-price">${currency(p.price)}</div></div><p class="product-category">${p.category}</p><div class="swatch-row"><div class="swatches" aria-label="Color options">${p.variants.map(v=>`<span class="swatch ${v.stock===0?'unavailable':''}" style="background:${v.color}" title="${v.name}${v.stock===0?' (sold out)':''}" role="img" aria-label="${v.name}${v.stock===0?', sold out':''}"></span>`).join('')}</div><button class="detail-link" data-open="${p.id}">${allSold?'View details':'Choose options'} <span aria-hidden="true">↗</span></button></div></article>`;
 }).join('');
}
function showDialog(id,origin){
 if(origin)returnFocus=origin;
 for(const d of document.querySelectorAll('dialog[open]'))if(d.id!==id)d.close();
 if(!$(id).open)$(id).showModal();
 document.body.style.overflow='hidden';
}
function closeDialog(id){
 if($(id).open)$(id).close();
}
for(const d of document.querySelectorAll('dialog')){
 d.addEventListener('close',()=>{if(!document.querySelector('dialog[open]')){document.body.style.overflow='';if(returnFocus?.isConnected)returnFocus.focus();else{const previous=returnFocus?.dataset?.open;const replacement=previous&&[...document.querySelectorAll('[data-open]')].find(b=>b.dataset.open===previous&&b.className===returnFocus.className);(replacement||$('cartButton')).focus();}returnFocus=null;}});
 d.addEventListener('click',e=>{if(e.target===d){if(submitting&&d.id==='checkoutDialog')return;const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close();}});
}
function openProduct(id,origin){
 const p=getProduct(id);if(!p)return;detail={pid:id,vid:p.variants[0].id};detailQty=1;renderDetail();showDialog('productDialog',origin);
 $('productDialog').querySelector('.icon-close').focus();
}
// Replaced buttons must never strand keyboard focus on body or a disabled node.
// Keep the logical control, then its enabled sibling, then a sensible local action.
function preserveFocus(container,focusKey){
 if(!focusKey||!container.open)return;
 const controls=[...container.querySelectorAll('[data-focus]')];
 const preferred=controls.find(x=>x.dataset.focus===focusKey);
 const enabled=el=>el&&el.isConnected&&!el.disabled&&!el.hidden;
 const focus=el=>{if(!enabled(el))return false;el.focus();return document.activeElement===el;};
 if(focus(preferred))return;
 if(/-(plus|minus)$/.test(focusKey)){
  const alternate=focusKey.replace(/-(plus|minus)$/,(_,direction)=>direction==='plus'?'-minus':'-plus');
  if(focus(controls.find(x=>x.dataset.focus===alternate)))return;
 }
 if(container.id==='productDialog'){
  if(focus(container.querySelector('#addToBag:not(:disabled)')))return;
  if(focus(container.querySelector('.variant-btn.selected')))return;
 }else if(container.id==='cartDialog'){
  if(focus(container.querySelector('.cart-empty [data-close]')))return;
  if(focus(container.querySelector('.cart-item [data-change="-1"]:not(:disabled)')))return;
 }
 focus(container.querySelector('.icon-close'));
}
function renderDetail(focusKey){
 if(!detail)return;
 const p=getProduct(detail.pid),v=getVariant(p,detail.vid);const inBag=quantityFor(cart,p.id,v.id),available=v.stock-inBag;
 detailQty=available>0?Math.min(Math.max(detailQty,1),available):0;
 const stock=available>0?`${available} available${inBag?` · ${inBag} in your bag`:''}`:v.stock===0?'This color is sold out.':'Available stock is already in your bag.';
 $('productContent').innerHTML=`<div class="detail-layout"><div class="detail-img"><img src="${imagePath(p,v)}" alt="Original illustration of ${p.name} in ${v.name}"></div><div class="detail-copy"><span class="eyebrow">${p.category.toUpperCase()}</span><h2 id="productTitle">${p.name}</h2><div class="detail-price">${currency(p.price)}</div><p class="description">${p.description}</p><ul>${p.details.map(x=>`<li>${x}</li>`).join('')}</ul><p class="variant-label">Color: ${v.name}</p><div class="variant-list" role="group" aria-label="Choose color">${p.variants.map(x=>`<button class="variant-btn ${x.id===v.id?'selected':''}" data-variant="${x.id}" data-focus="variant-${x.id}" aria-pressed="${x.id===v.id}"><span class="swatch" style="background:${x.color}" aria-hidden="true"></span>${x.name} ${x.stock===0?'<span class="sold-label">Sold out</span>':''}</button>`).join('')}</div><div class="qty-row"><span id="detailStock" class="stock-message ${available===0?'sold':''}" role="status">${stock}</span><div class="stepper" aria-label="Quantity"><button id="detailMinus" data-detail-qty="-1" data-focus="detail-minus" aria-label="Decrease quantity" ${detailQty<=1?'disabled':''}>−</button><output id="detailQty" aria-label="Selected quantity">${detailQty}</output><button id="detailPlus" data-detail-qty="1" data-focus="detail-plus" aria-label="Increase quantity" ${detailQty>=available?'disabled':''}>+</button></div></div><button type="button" class="btn primary full" id="addToBag" ${available===0?'disabled':''}>${available>0?`Add to bag · ${currency(p.price*detailQty)}`:v.stock===0?'Sold out':'Stock limit reached'}</button><p class="detail-footer-note">Fictional product · Demo inventory · No real purchase available.</p></div></div>`;
 preserveFocus($('productDialog'),focusKey);
}
function openCart(origin){renderCart();showDialog('cartDialog',origin);$('cartDialog').querySelector('.icon-close').focus();}
function renderCart(focusKey){
 const sums=totals(cart);renderCount();
 if(!cart.length){$('cartBody').innerHTML='<div class="cart-empty"><h3>Your bag is empty.</h3><p>Explore the collection and add an object to your bag.</p><button class="btn secondary" data-close="cartDialog">Continue browsing</button>'+(pending?'<p><button class="btn primary" id="previewCheckout">Resolve previous demo order</button></p>':'')+'</div>';$('cartSummary').innerHTML='';preserveFocus($('cartDialog'),focusKey);return;}
 $('cartBody').innerHTML=cart.map(x=>{
 const p=getProduct(x.productId),v=getVariant(p,x.variantId),k=key(p.id,v.id);
 return `<article class="cart-item" data-line="${k}"><img src="${imagePath(p,v)}" alt="${p.name}, ${v.name}"><div><h3>${p.name}</h3><p>${v.name} · ${currency(p.price)} each</p><div class="cart-controls"><div class="stepper"><button data-item="${k}" data-change="-1" data-focus="${k}-minus" aria-label="Decrease ${p.name} ${v.name} quantity">−</button><output aria-label="${p.name} ${v.name} quantity">${x.quantity}</output><button data-item="${k}" data-change="1" data-focus="${k}-plus" aria-label="Increase ${p.name} ${v.name} quantity" ${x.quantity>=v.stock?'disabled':''}>+</button></div><button class="remove-btn" data-remove="${k}" data-focus="${k}-remove" aria-label="Remove ${p.name}, ${v.name}">Remove</button></div><span class="cart-max-note">${x.quantity>=v.stock?'Stock limit reached':`${v.stock-x.quantity} more available`}</span></div><span class="cart-price">${currency(p.price*x.quantity)}</span></article>`;
 }).join('');
 const remaining=Math.max(0,FREE_SHIPPING-sums.subtotal);
 $('cartSummary').innerHTML=`<div class="shipping-hint">${remaining?`Add ${currency(remaining)} for free demo shipping.`:'You qualify for free demo shipping.'}<div class="shipping-progress" role="progressbar" aria-label="Shipping threshold" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.min(100,Math.round(sums.subtotal/FREE_SHIPPING*100))}"><span style="width:${Math.min(100,sums.subtotal/FREE_SHIPPING*100)}%"></span></div></div><div class="summary-line"><span>Subtotal</span><strong id="cartSubtotal">${currency(sums.subtotal)}</strong></div><div class="summary-line"><span>Demo shipping</span><span id="cartShipping">${sums.shipping?currency(sums.shipping):'Free'}</span></div><div class="summary-line total"><span>Estimated total</span><span id="cartTotal">${currency(sums.total)}</span></div><p class="muted-small">USD · Tax is not calculated in this demonstration. The next step records only a fictional local order.</p><button id="previewCheckout" class="btn primary full">Review demo order <span aria-hidden="true">↗</span></button>`;
 preserveFocus($('cartDialog'),focusKey);
}
function orderLines(items){return items.map(x=>{const p=getProduct(x.productId),v=getVariant(p,x.variantId);return p&&v?'<li><span>'+p.name+'<small>'+v.name+' × '+x.quantity+'</small></span><strong>'+currency(p.price*x.quantity)+'</strong></li>':'';}).join('');}
function openCheckout(){
 if(!cart.length&&!pending)return;
 const items=pending?.items||cart.map(x=>({...x})),subtotal=items.reduce((sum,x)=>sum+(getProduct(x.productId)?.price||0)*x.quantity,0),shipping=subtotal>=FREE_SHIPPING?0:895,total=subtotal+shipping;
 $('checkoutBody').innerHTML=`<h2 id="checkoutTitle">Review your demo order</h2><div class="checkout-banner"><strong>Fictional server demo only.</strong><br>No payment, customer details, shipping address or external submission. Confirmation changes synthetic stock in your isolated temporary server workspace.</div>${pending?'<div class="order-alert">A previous attempt may have completed. Retry the same request safely; it will not create a second order.</div>':''}<ul class="checkout-lines">${orderLines(items)}</ul><div class="summary-line"><span>Subtotal</span><span>${currency(subtotal)}</span></div><div class="summary-line"><span>Demo shipping</span><span>${shipping?currency(shipping):'Free'}</span></div><div class="summary-line total"><span>Estimated total</span><span id="checkoutTotal">${currency(total)}</span></div><p class="muted-small">USD · Tax excluded · Server verifies exact prices and remaining stock on confirmation.</p><label class="confirm-order"><input id="confirmOrder" type="checkbox"> <span>I confirm this is a fictional demo order, with no real payment or delivery.</span></label><div id="orderAlert" class="order-alert" role="alert" hidden></div><button id="placeOrder" class="btn primary full" disabled>${pending?'Retry same demo order':'Place fictional order'}</button><button id="checkoutBack" class="btn secondary full" style="margin-top:8px">Back to bag</button>`;
 showDialog('checkoutDialog');$('checkoutDialog').querySelector('.icon-close').focus();
 $('confirmOrder').addEventListener('change',()=>{$('placeOrder').disabled=!$('confirmOrder').checked||!online||submitting;});
}
function showReceipt(order,replayed=false){
 const items=order.items.map(x=>`<li><span>${x.productName}<small>${x.variantName} × ${x.quantity}</small></span><strong>${currency(x.lineTotal)}</strong></li>`).join('');
 $('receiptBody').innerHTML=`<div class="receipt-mark" aria-hidden="true">✓</div><h2 id="receiptTitle">Demo order recorded.</h2><p class="receipt-status">${order.status} · FICTIONAL DEMO</p><p class="receipt-id">${order.id}</p><p>${replayed?'Your existing order was recovered; no duplicate created.':'Your isolated demo workspace has been updated. It resets after inactivity or a server restart.'} No payment or delivery will occur.</p><ul class="checkout-lines">${items}</ul><div class="summary-line"><span>Subtotal</span><strong>${currency(order.subtotal)}</strong></div><div class="summary-line"><span>Demo shipping</span><span>${order.shipping?currency(order.shipping):'Free'}</span></div><div class="summary-line total"><span>Recorded total</span><span id="receiptTotal">${currency(order.total)}</span></div><div class="receipt-actions"><button class="btn primary full" data-close="receiptDialog">Continue browsing</button><a href="/ops.html">View local order console ↗</a></div>`;
 showDialog('receiptDialog');$('receiptDialog').querySelector('.icon-close').focus();
}
async function placeOrder(){
 if(submitting||!$('confirmOrder')?.checked||!online)return;
 const items=cart.map(x=>({...x}));
 if(!pending&&!items.length)return;
 const attempt=pending||{key:crypto.randomUUID(),items};
 saveAttempt(attempt);submitting=true;
 $('placeOrder').disabled=true;$('placeOrder').textContent='Recording local order…';$('checkoutBack').disabled=true;$('checkoutDialog').querySelector('.icon-close').disabled=true;$('orderAlert').hidden=true;
 let result;
 try{
  result=await api('/api/orders',{method:'POST',body:JSON.stringify({...attempt,confirmed:true})});
  saveAttempt(null);cart=[];saveCart();try{await refreshCatalog()}catch{online=false};showReceipt(result.order,result.replayed);
 }catch(err){
  if(err.status===409||err.status===400){saveAttempt(null);try{await refreshCatalog()}catch{online=false}}
  const alert=$('orderAlert');alert.hidden=false;alert.textContent=err.status===409?err.message+' Your bag has been refreshed; go back and review before confirming again.':err.message+' If the result is uncertain, retry the same stored request.';
  $('placeOrder').textContent=pending?'Retry same demo order':'Review bag before retry';
  $('placeOrder').disabled=!pending||!online;
 }finally{submitting=false;if($('checkoutBack'))$('checkoutBack').disabled=false;$('checkoutDialog').querySelector('.icon-close').disabled=false}
}
$('checkoutDialog').addEventListener('cancel',event=>{if(submitting)event.preventDefault()});
$('categories').addEventListener('click',e=>{const b=e.target.closest('[data-category]');if(b)selectCategory(b.dataset.category);});
$('search').addEventListener('input',e=>{filters.query=e.target.value;renderCatalog();});
$('sort').addEventListener('change',e=>{filters.sort=e.target.value;renderCatalog();});
$('stockOnly').addEventListener('change',e=>{filters.inStock=e.target.checked;renderCatalog();});
$('resetFilters').addEventListener('click',reset);$('emptyReset').addEventListener('click',reset);
$('productGrid').addEventListener('click',e=>{const b=e.target.closest('[data-open]');if(b)openProduct(b.dataset.open,b);});
document.querySelector('.main-nav').addEventListener('click',e=>{const a=e.target.closest('a');if(a)selectCategory(a.dataset.navCategory||'All');});
$('cartButton').addEventListener('click',()=>openCart($('cartButton')));
document.body.addEventListener('click',e=>{
 const close=e.target.closest('[data-close]');if(close){closeDialog(close.dataset.close);return;}
 const variant=e.target.closest('[data-variant]');if(variant&&detail){detail.vid=variant.dataset.variant;detailQty=1;renderDetail(variant.dataset.focus);return;}
 const qty=e.target.closest('[data-detail-qty]');if(qty&&detail){detailQty+=Number(qty.dataset.detailQty);renderDetail(qty.dataset.focus);return;}
 if(e.target.closest('#addToBag')&&detail&&detailQty>0){try{cart=add(cart,detail.pid,detail.vid,detailQty);saveCart();openCart();announce('Added to your bag.');}catch(err){announce(err.message);renderDetail();}return;}
 const change=e.target.closest('[data-item][data-change]');if(change){const [pid,vid]=change.dataset.item.split(':');const n=quantityFor(cart,pid,vid)+Number(change.dataset.change);try{cart=setQuantity(cart,pid,vid,n);saveCart();renderCart(change.dataset.focus);announce(n?'Bag updated.':'Item removed.');}catch(err){announce(err.message);}return;}
 const remove=e.target.closest('[data-remove]');if(remove){const [pid,vid]=remove.dataset.remove.split(':');cart=setQuantity(cart,pid,vid,0);saveCart();renderCart(remove.dataset.focus);announce('Item removed.');return;}
 if(e.target.closest('#previewCheckout')){openCheckout();return;}
 if(e.target.closest('#checkoutBack')){if(!submitting)openCart();return;}
 if(e.target.closest('#placeOrder')){placeOrder();return;}
});
renderCount();renderCatalog();
(async()=>{try{const ws=await session();if(ws.fresh&&pending){saveAttempt(null);cart=[];saveCart();announce("A fresh fictional workspace started; previous simulated state expired.")}if(pending){const data=await api('/api/orders');const existing=data.orders.find(o=>o.key===pending.key);if(existing){saveAttempt(null);cart=[];saveCart();await refreshCatalog();showReceipt(existing,true);return;}}await refreshCatalog();}catch(err){online=false;$('catalogAlert').hidden=false;$('catalogAlert').textContent='The fictional backend demo is unavailable or waking up. Reload to start an isolated workspace; demo orders are disabled.'}})();
