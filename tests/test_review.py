"""Independent local HTTP regression checks; no real orders or payments."""
import concurrent.futures
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
import server

class ReviewAPI(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.server=server.make_server(Path(self.temp.name)/'review.sqlite',port=0,quiet=True)
        self.port=self.server.server_port
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def req(self,method,path,body=None,headers=None):
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=6)
        try:
            conn.request(method,path,body,headers or {})
            r=conn.getresponse();raw=r.read()
            return r.status,json.loads(raw) if r.getheader('Content-Type','').startswith('application/json') else raw
        finally:conn.close()
    def post(self,path,raw,headers=None):
        return self.req('POST',path,raw,headers or {'Content-Type':'application/json'})
    def order(self,key,qty):
        return self.post('/api/orders',json.dumps({'key':key,'items':[{'productId':'arc-lamp','variantId':'sage','quantity':qty}],'confirmed':True}).encode())
    def stock(self):
        cat=self.req('GET','/api/catalog')[1]
        return next(v['stock'] for p in cat['products'] if p['id']=='arc-lamp' for v in p['variants'] if v['id']=='sage')
    def test_bad_framing_invalid_utf8_and_no_mutation(self):
        for raw,headers,expected in [(b'',None,413),(b'x'*(server.MAX_BODY+1),None,413),
            (b'{}',{'Content-Type':'application/json','Content-Length':'+2'},400),
            (b'{}',{'Content-Type':'application/json','Transfer-Encoding':'chunked'},400),
            (b'\xff',None,400),(b'{"x":Infinity}',None,400),
            (b'{"key":"x","key":"y"}',None,400)]:
            with self.subTest(raw=raw[:12],headers=headers):
                code,data=self.post('/api/orders',raw,headers);self.assertEqual(code,expected);self.assertIn('error',data)
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=6)
        try:
            conn.putrequest('POST','/api/orders');conn.putheader('Content-Type','application/json')
            conn.putheader('Content-Length','2');conn.putheader('Content-Length','100');conn.endheaders();conn.send(b'{}')
            r=conn.getresponse();self.assertEqual(r.status,400);r.read()
        finally:conn.close()
        self.assertEqual(self.stock(),4);self.assertEqual(self.req('GET','/api/orders')[1]['orders'],[])
    def test_concurrent_cancel_replenishes_once_and_resale(self):
        self.assertEqual(self.stock(),4)
        status,body=self.order('original-order-001',4);self.assertEqual(status,201)
        oid=body['order']['id'];self.assertEqual(self.stock(),0)
        path='/api/orders/'+oid+'/status'; raw=b'{"status":"cancelled"}'
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results=list(pool.map(lambda _:self.post(path,raw),range(6)))
        self.assertTrue(all(code==200 and data['order']['status']=='cancelled' for code,data in results))
        self.assertEqual(self.stock(),4)
        self.assertEqual(self.order('fresh-order-002',4)[0],201);self.assertEqual(self.stock(),0)
        self.assertEqual(self.post(path,raw)[0],200);self.assertEqual(self.stock(),0)
        old=self.order('original-order-001',4);self.assertEqual(old[0],200);self.assertEqual(old[1]['order']['status'],'cancelled')
        self.assertEqual(len(self.req('GET','/api/orders')[1]['orders']),2)
    def test_admin_scope_cross_origin_and_payment_fields(self):
        self.assertEqual(self.server.server_address[0],'127.0.0.1')
        self.assertEqual(self.req('GET','/ops',headers={'Host':'not-local.invalid'})[0],403)
        self.assertEqual(self.req('GET','/api/orders',headers={'Host':'not-local.invalid'})[0],403)
        status,body=self.order('test-order-001',2);self.assertEqual(status,201)
        path='/api/orders/'+body['order']['id']+'/status'
        self.assertEqual(self.post(path,b'{"status":"cancelled"}',{'Content-Type':'application/json','Origin':'https://example.invalid'})[0],403)
        self.assertEqual(self.stock(),2)
        self.assertEqual(self.post('/api/orders',b'{"key":"invalid-order","items":[],"confirmed":true,"card":"fictional-not-accepted"}')[0],400)
        self.assertEqual(self.post(path,b'{"status":"cancelled"}')[0],200)
        self.assertEqual(self.stock(),4)
