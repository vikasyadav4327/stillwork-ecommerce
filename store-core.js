import {photoAssets} from './assets/manifest.js';
/** Pure shop catalog and cents-safe cart calculations. All data is explicitly fictional. */
export const products = [
 {id:'arc-lamp',art:'lamp',name:'Arc Task Lamp',category:'Lighting',price:9600,tag:'Featured',description:'A compact, softly curved desk lamp with a weighted base and an adjustable-looking sculptural silhouette. A calmer light for a working corner.',details:['Powder-coated finish','Compact footprint','Illustrated concept product'],variants:[{id:'sage',name:'Sage',color:'#91a58b',stock:4},{id:'ink',name:'Ink',color:'#434b4a',stock:2}]},
 {id:'settle-mat',art:'mat',name:'Settle Desk Mat',category:'Desk essentials',price:4200,tag:'',description:'Create a warm, orderly work surface with this soft-textured mat. Rounded corners and a quiet palette ground your desk.',details:['Soft felt concept','Large work surface','Illustrated concept product'],variants:[{id:'sand',name:'Sand',color:'#d0b887',stock:6},{id:'forest',name:'Forest',color:'#4d6b54',stock:4}]},
 {id:'orbit-cup',art:'cup',name:'Orbit Pen Cup',category:'Desk essentials',price:2800,tag:'New',description:'Keep pencils, brushes and small tools in one serene, fluted cylinder. A tactile touch of texture beside your notebook.',details:['Fluted stoneware concept','Soft matte finish','Illustrated concept product'],variants:[{id:'chalk',name:'Chalk',color:'#e5dfcd',stock:5},{id:'terra',name:'Terracotta',color:'#c67b60',stock:0}]},
 {id:'ridge-tray',art:'tray',name:'Ridge Catchall',category:'Objects',price:3400,tag:'',description:'A simple raised rim gives a home to loose keys, clips and small essentials. Soft neutrals bring order to the everyday.',details:['Rounded rectangular form','Matte ceramic concept','Illustrated concept product'],variants:[{id:'oat',name:'Oat',color:'#c9bea6',stock:5},{id:'clay',name:'Clay',color:'#af765f',stock:4}]},
 {id:'pillar-clock',art:'clock',name:'Pillar Clock',category:'Objects',price:5400,tag:'',description:'An arch-shaped clock with a legible face, intended as a quiet marker of time rather than a distraction.',details:['Sculptural arched case','Minimal dial concept','Illustrated concept product'],variants:[{id:'olive',name:'Olive',color:'#8b936b',stock:3},{id:'chalk',name:'Chalk',color:'#e5dfcd',stock:3}]},
 {id:'frame-notebook',art:'notebook',name:'Frame Notebook',category:'Desk essentials',price:2200,tag:'',description:'A cloth-bound design with a subtle cover detail, ready for the day’s sketches, checklists and thoughtful notes.',details:['Cloth cover concept','Lay-flat style','Illustrated concept product'],variants:[{id:'moss',name:'Moss',color:'#71886a',stock:0},{id:'ink',name:'Ink',color:'#434b4a',stock:4}]},
 {id:'pebble-rest',art:'cable',name:'Pebble Cable Rest',category:'Desk essentials',price:1800,tag:'',description:'A small rounded rest keeps a charging cable from wandering across the table. An understated shape for small routines.',details:['Rounded form','Two cable grooves','Illustrated concept product'],variants:[{id:'sand',name:'Sand',color:'#d0b887',stock:8},{id:'charcoal',name:'Charcoal',color:'#697171',stock:3}]},
 {id:'loop-bookends',art:'bookends',name:'Loop Bookends',category:'Objects',price:6800,tag:'Sold out',description:'A pair of arches that stand together or apart, giving books a deliberate place on the shelf.',details:['Pair of two','Sculptural arch design','Illustrated concept product'],variants:[{id:'sand',name:'Sand',color:'#d0b887',stock:0},{id:'ink',name:'Ink',color:'#434b4a',stock:0}]}
];
export const currency = n => new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(n/100);
export const getProduct = id=>products.find(p=>p.id===id);
export const getVariant = (p,id)=>p?.variants.find(v=>v.id===id);
export const imagePath=(p,v=p.variants[0])=>`assets/${p.art}-${v.id}.${photoAssets.includes(p.art+'-'+v.id+'.jpg')?'jpg':'svg'}`;
export const fallbackImage=(p,v=p.variants[0])=>`assets/${p.art}-${v.id}.svg`;
export function replaceCatalog(items){if(!Array.isArray(items)||items.length===0)throw new Error('Catalog unavailable');products.splice(0,products.length,...items);}
export const key=(productId,variantId)=>productId+':'+variantId;
export const FREE_SHIPPING=10000, SHIPPING=895;
export function sanitizeCart(raw) {
 const safe=[];if(!Array.isArray(raw))return safe;
 for(const row of raw){
  if(!row||typeof row!=='object')continue;
  const p=getProduct(row.productId),v=getVariant(p,row.variantId);
  if(!p||!v||!Number.isSafeInteger(row.quantity)||row.quantity<1||v.stock<1)continue;
  const prior=safe.find(x=>key(x.productId,x.variantId)===key(p.id,v.id));
  if(prior)prior.quantity=Math.min(v.stock,prior.quantity+Math.min(v.stock,row.quantity));
  else safe.push({productId:p.id,variantId:v.id,quantity:Math.min(row.quantity,v.stock)});
 }
 return safe;
}
export function quantityFor(cart,p,v){return cart.find(x=>x.productId===p&&x.variantId===v)?.quantity||0;}
export function setQuantity(cart,pid,vid,n){
 const p=getProduct(pid),v=getVariant(p,vid);
 if(!p||!v||!Number.isSafeInteger(n)||n<0||n>v.stock)throw Error('Requested quantity is outside available stock.');
 return sanitizeCart([...cart.filter(x=>x.productId!==pid||x.variantId!==vid),...(n?[{productId:pid,variantId:vid,quantity:n}]:[])]);
}
export function add(cart,pid,vid,n){if(!Number.isSafeInteger(n)||n<1)throw Error('Choose a positive whole quantity.');return setQuantity(cart,pid,vid,quantityFor(cart,pid,vid)+n);}
export function totals(cart){
 const safe=sanitizeCart(cart);const subtotal=safe.reduce((s,x)=>s+getProduct(x.productId).price*x.quantity,0);
 const shipping=subtotal===0||subtotal>=FREE_SHIPPING?0:SHIPPING;
 return {count:safe.reduce((s,x)=>s+x.quantity,0),subtotal,shipping,total:subtotal+shipping};
}
export function filteredProducts({category='All',query='',sort='featured',inStock=false}={}){
 let list=products.filter(p=>(category==='All'||p.category===category)&&(!inStock||p.variants.some(v=>v.stock>0))&&[p.name,p.category,p.description,...p.variants.map(v=>v.name)].join(' ').toLowerCase().includes(query.trim().toLowerCase()));
 if(sort==='price-asc')list.sort((a,b)=>a.price-b.price||a.name.localeCompare(b.name));
 if(sort==='price-desc')list.sort((a,b)=>b.price-a.price||a.name.localeCompare(b.name));
 if(sort==='name')list.sort((a,b)=>a.name.localeCompare(b.name));
 return list;
}
