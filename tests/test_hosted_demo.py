"""Actual HTTP hosted-demo isolation and security regression tests."""
import http.client,json,tempfile,threading,unittest,uuid
from pathlib import Path
import hosted_server as hosted

class HostedDemoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.server=hosted.make_hosted_server(Path(self.tmp.name),0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.port=self.server.server_port;self.origin=self.server.expected_origin
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.tmp.cleanup()
    def call(self,method,path,session=None,body=None,headers=None,raw=False):
        h={}
        if session:h["Cookie"]=session[0];h["X-Demo-CSRF"]=session[1]
        if method=="POST":h["Origin"]=self.origin;h["Content-Type"]="application/json"
        h.update(headers or {})
        data=body if raw else (json.dumps(body) if body is not None else None)
        c=http.client.HTTPConnection("127.0.0.1",self.port,timeout=6)
        try:
            c.request(method,path,body=data,headers=h);r=c.getresponse();b=r.read()
            return r.status,json.loads(b) if r.getheader("Content-Type","").startswith("application/json") else b,dict(r.getheaders())
        finally:c.close()
    def session(self):
        code,body,h=self.call("GET","/api/session");self.assertEqual(code,200)
        cookie=h["Set-Cookie"];self.assertIn("HttpOnly",cookie);self.assertIn("SameSite=Strict",cookie)
        self.assertNotIn("Secure",cookie) # local test only
        return cookie.split(";",1)[0],body["csrfToken"]
    def order(self,session,q=1,key=None):
        return self.call("POST","/api/orders",session,{"key":key or str(uuid.uuid4()),"confirmed":True,
              "items":[{"productId":"arc-lamp","variantId":"sage","quantity":q}]})
    def stock(self,session):
        cat=self.call("GET","/api/catalog",session)[1]
        return next(v["stock"] for p in cat["products"] if p["id"]=="arc-lamp" for v in p["variants"] if v["id"]=="sage")
    def test_two_visitors_isolated_orders_stock_and_cancel(self):
        a,b=self.session(),self.session();self.assertNotEqual(a,b)
        r=self.order(a,3);self.assertEqual(r[0],201);oid=r[1]["order"]["id"]
        self.assertEqual(self.stock(a),1);self.assertEqual(self.stock(b),4)
        self.assertEqual(self.call("GET","/api/orders",b)[1]["orders"],[])
        path="/api/orders/"+oid+"/status"
        self.assertEqual(self.call("POST",path,b,{"status":"cancelled"})[0],404)
        self.assertEqual(self.call("POST",path,a,{"status":"packing"})[0],200)
        self.assertEqual(self.call("POST",path,a,{"status":"cancelled"})[0],200)
        self.assertEqual(self.call("POST",path,a,{"status":"cancelled"})[0],200)
        self.assertEqual(self.stock(a),4);self.assertEqual(self.stock(b),4)
        self.assertEqual(self.call("POST","/api/reset",a,{})[0],200)
        self.assertEqual(self.call("GET","/api/orders",a)[1]["orders"],[])
    def test_session_cookie_required_csrf_and_origin(self):
        a=self.session()
        self.assertEqual(self.call("GET","/api/orders")[0],403)
        self.assertEqual(self.call("POST","/api/reset",None,{})[0],403)
        self.assertEqual(self.call("POST","/api/reset",a,{},{"X-Demo-CSRF":"wrong"})[0],403)
        self.assertEqual(self.call("POST","/api/reset",a,{},{"Origin":"https://evil.invalid"})[0],403)
        self.assertEqual(self.call("GET","/api/session",headers={"Origin":"https://evil.invalid"})[0],403)
        self.assertEqual(self.call("GET","/api/session",headers={"Host":"evil.invalid"})[0],403)
        self.assertEqual(self.call("GET","/api/session",headers={"Sec-Fetch-Site":"cross-site"})[0],403)
        self.assertEqual(self.call("GET","/healthz")[1],{"ok":True})
        self.assertEqual(self.call("GET","/hosted_server.py")[0],404)
        self.assertEqual(self.call("GET","/assets/../server.py")[0],404)
    def test_missing_origin_and_private_or_invalid_fields(self):
        a=self.session()
        c=http.client.HTTPConnection("127.0.0.1",self.port)
        try:
            c.request("POST","/api/reset",body="{}",headers={"Cookie":a[0],"X-Demo-CSRF":a[1],"Content-Type":"application/json"})
            r=c.getresponse();self.assertEqual(r.status,403);r.read()
        finally:c.close()
        valid={"key":str(uuid.uuid4()),"confirmed":True,"items":[{"productId":"arc-lamp","variantId":"sage","quantity":1}]}
        for body in [{**valid,"name":"not accepted"},{**valid,"card":"not accepted"},{**valid,"key":"no_freeform_data"}]:
            self.assertEqual(self.call("POST","/api/orders",a,body)[0],400)
        for raw in [b'{"x":NaN}',b'{"key":"a","key":"b"}',b'\xff']:
            self.assertEqual(self.call("POST","/api/orders",a,raw,raw=True)[0],400)
        self.assertEqual(self.call("POST","/api/orders",a,b'x'*(hosted.BODY_LIMIT+1),raw=True)[0],413)
        self.assertEqual(self.stock(a),4);self.assertEqual(self.call("GET","/api/orders",a)[1]["orders"],[])
    def test_session_expiry_and_cap(self):
        now=[0.0];manager=hosted.Sessions(Path(self.tmp.name)/"separate",clock=lambda:now[0],cap=1,ttl=10)
        with manager.lease(None,True) as (token,old,new):
            self.assertTrue(new);db=old.db;self.assertTrue(db.is_file())
        with self.assertRaises(hosted.Problem) as ex:
            with manager.lease(None,True):pass
        self.assertEqual(ex.exception.status,503)
        now[0]=11
        with manager.lease(None,True) as (second,_,new):self.assertNotEqual(token,second)
        self.assertFalse(db.exists())
        with self.assertRaises(hosted.Problem):
            with manager.lease(token,False):pass
    def test_production_secure_cookie_and_https_origin(self):
        # Exercise real production mode locally only; no external network.
        with hosted.make_hosted_server(Path(self.tmp.name)/"production",0,deployment=True,expected_host="demo.example.invalid") as s:
            thread=threading.Thread(target=s.serve_forever,daemon=True);thread.start()
            try:
                c=http.client.HTTPConnection("127.0.0.1",s.server_port);c.request("GET","/api/session",headers={"Host":"demo.example.invalid","Origin":"https://demo.example.invalid"})
                r=c.getresponse();self.assertEqual(r.status,200);cookie=r.getheader("Set-Cookie");r.read();c.close()
                self.assertIn("__Host-stillwork_demo=",cookie);self.assertIn("Secure",cookie);self.assertIn("HttpOnly",cookie);self.assertIn("SameSite=Strict",cookie)
                self.assertNotIn("Domain=",cookie);self.assertEqual(s.server_address[0],"0.0.0.0")
                c=http.client.HTTPConnection("127.0.0.1",s.server_port);c.request("GET","/api/session",headers={"Host":"demo.example.invalid","Origin":"http://demo.example.invalid"})
                r=c.getresponse();self.assertEqual(r.status,403);r.read();c.close()
            finally:s.shutdown();thread.join()
    def test_rate_limit_and_order_limit(self):
        a=self.session()
        # Distinct rate cap test, not modifying production constant on disk.
        original=hosted.SESSION_LIMIT;hosted.SESSION_LIMIT=2
        try:self.assertEqual(self.call("GET","/api/catalog",a)[0],200);self.assertEqual(self.call("GET","/api/catalog",a)[0],429)
        finally:hosted.SESSION_LIMIT=original
        b=self.session();limit=hosted.ORDER_LIMIT;hosted.ORDER_LIMIT=1
        try:
            k=str(uuid.uuid4());self.assertEqual(self.order(b,key=k)[0],201)
            self.assertEqual(self.order(b,key=k)[0],200)
            self.assertEqual(self.order(b)[0],409)
        finally:hosted.ORDER_LIMIT=limit
if __name__=="__main__":unittest.main()
