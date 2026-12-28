/* Same-origin real Python/SQLite visitor-isolated demo API. No payments or personal data. */
export const cartKey='stillwork-hosted-demo-cart-v1',attemptKey='stillwork-hosted-demo-attempt-v1';
let bootstrap=null;
async function request(path,options={}){
 const res=await fetch(path,{...options,credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json',...(options.headers||{})}});
 let body;try{body=await res.json()}catch{throw Error('Demo server response unavailable. Reload this fictional preview.')}
 if(!res.ok){const e=new Error(body.error||'Demo unavailable.');e.code=body.code;e.status=res.status;throw e;}return body;
}
export async function session(){
 if(!bootstrap)bootstrap=request('/api/session');
 return bootstrap;
}
export async function hostedApi(path,options={}){
 const token=await session();
 const headers=options.method==='POST'?{'X-Demo-CSRF':token.csrfToken}:{};
 return request(path,{...options,headers});
}
export async function resetWorkspace(){
 await hostedApi('/api/reset',{method:'POST',body:'{}'});
 for(const k of [cartKey,attemptKey])try{sessionStorage.removeItem(k)}catch{}
 location.reload();
}
