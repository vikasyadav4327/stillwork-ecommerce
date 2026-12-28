import {hostedApi, resetWorkspace} from './hosted-api.js';
const $=id=>document.getElementById(id);
const currency=n=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(n/100);
let orders=[],products=[],busy=false;
function notice(s,error=false){$('opsAlert').hidden=false;$('opsAlert').textContent=s;$('opsAlert').classList.toggle('error',error)}
async function api(path,opts={}){return hostedApi(path,opts);}
function cell(value){const td=document.createElement('td');td.textContent=String(value);return td;}
function renderOrders(){
 const parent=$('orderList');parent.replaceChildren();
 const selection=$('statusFilter').value,visible=orders.filter(o=>selection==='all'||o.status===selection);
 if(!visible.length){const p=document.createElement('p');p.className='ops-empty';p.textContent='No demo orders match this filter. Go to the storefront to record a fictional order.';parent.append(p);return}
 for(const order of visible){
  const article=document.createElement('article');article.className='order-card';
  const controls=order.status==='pending'?['packing','cancelled']:order.status==='packing'?['completed','cancelled']:[];
  const heading=document.createElement('div');heading.className='order-heading';
  const left=document.createElement('div');const title=document.createElement('h3');title.textContent=order.id;const date=document.createElement('small');date.textContent=new Date(order.createdAt).toLocaleString();left.append(title,date);
  const right=document.createElement('div');right.className='order-right';const status=document.createElement('span');status.className='status-pill '+order.status;status.textContent=order.status;const value=document.createElement('strong');value.textContent=currency(order.total);right.append(status,value);heading.append(left,right);
  const list=document.createElement('ul');list.className='ops-lines';for(const item of order.items){const li=document.createElement('li');li.textContent=item.productName+' · '+item.variantName+' × '+item.quantity+' — '+currency(item.lineTotal);list.append(li)}
  const buttons=document.createElement('div');buttons.className='order-actions';for(const target of controls){const b=document.createElement('button');b.className='btn '+(target==='cancelled'?'secondary':'primary');b.type='button';b.dataset.order=order.id;b.dataset.target=target;b.textContent=target==='packing'?'Start packing':target==='completed'?'Mark completed':'Cancel demo order';b.setAttribute('aria-label',b.textContent+' '+order.id);buttons.append(b)}
  article.append(heading,list,buttons);parent.append(article);
 }
}
function render(){
 $('metricOrders').textContent=orders.length;$('metricPending').textContent=orders.filter(o=>o.status==='pending').length;$('metricValue').textContent=currency(orders.filter(o=>o.status!=='cancelled').reduce((sum,o)=>sum+o.total,0));$('metricStock').textContent=products.flatMap(p=>p.variants).filter(v=>v.stock>0).length;
 renderOrders();const body=$('inventory');body.replaceChildren();for(const p of products)for(const v of p.variants){const row=document.createElement('tr');row.append(cell(p.name),cell(v.name),cell(currency(p.price)),cell(v.stock),cell(v.stock>0?'In stock':'Sold out'));body.append(row);}
}
async function refresh(){const [a,b]=await Promise.all([api('/api/orders'),api('/api/catalog')]);orders=a.orders;products=b.products;render();}
$('statusFilter').addEventListener('change',renderOrders);
$('refresh').addEventListener('click',async()=>{try{await refresh();notice('Your fictional workspace refreshed.')}catch(e){notice(e.message,true)}});
$('orderList').addEventListener('click',async e=>{
 const b=e.target.closest('[data-order][data-target]');if(!b||busy)return;
 if(b.dataset.target==='cancelled'&&!window.confirm('Cancel this fictional demo order and restore its local inventory?'))return;
 busy=true;b.disabled=true;const id=b.dataset.order,target=b.dataset.target;
 try{await api('/api/orders/'+encodeURIComponent(id)+'/status',{method:'POST',body:JSON.stringify({status:target})});await refresh();notice('Demo order '+id+' updated to '+target+'.');$('opsAlert').tabIndex=-1;$('opsAlert').focus()}catch(e){notice(e.message,true);b.disabled=false}finally{busy=false}
});
refresh().catch(e=>notice('Demo backend unavailable: '+e.message,true));

$('resetWorkspace').addEventListener('click',async()=>{if(!window.confirm('Reset only your own fictional workspace?'))return;try{await resetWorkspace()}catch(e){notice(e.message,true)}});
