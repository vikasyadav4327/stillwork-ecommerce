"""Real local HTTP/SQLite acceptance tests; temporary databases only."""
import concurrent.futures
import http.client
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server


def item(pid="arc-lamp",vid="sage",q=1):
    return {"productId":pid,"variantId":vid,"quantity":q}


class StoreAPITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"qa.sqlite"
        self.start()
    def start(self):
        self.server=server.make_server(self.db,port=0,quiet=True)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.port=self.server.server_port
    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
    def tearDown(self):
        self.stop();self.temp.cleanup()
    def request(self,method,path,body=None,headers=None,raw=False):
        con=http.client.HTTPConnection("127.0.0.1",self.port,timeout=20)
        try:
            data=None if body is None else (body if raw else json.dumps(body))
            opts={"Content-Type":"application/json"} if data is not None else {}
            opts.update(headers or {})
            con.request(method,path,data,opts)
            resp=con.getresponse()
            content=resp.read()
            result=json.loads(content) if resp.getheader("Content-Type","").startswith("application/json") else content
            return resp.status,result
        finally: con.close()
    def post_order(self,key="order-key-01",items=None,confirmed=True,**extra):
        return self.request("POST","/api/orders",{"key":key,"items":items if items is not None else [item()],"confirmed":confirmed,**extra})
    def stock(self,pid="arc-lamp",vid="sage"):
        code,data=self.request("GET","/api/catalog")
        self.assertEqual(code,200)
        return next(v["stock"] for p in data["products"] if p["id"]==pid for v in p["variants"] if v["id"]==vid)
    def orders(self):
        return self.request("GET","/api/orders")[1]["orders"]

    def test_catalog_baseline_exact_cents(self):
        code,data=self.request("GET","/api/catalog")
        self.assertEqual(code,200);self.assertEqual(len(data["products"]),8)
        p=next(p for p in data["products"] if p["id"]=="arc-lamp")
        self.assertEqual(p["price"],9600);self.assertEqual(self.stock(),4)
        self.assertEqual(data["currency"],"USD")
        self.assertEqual(data["shipping"],895);self.assertEqual(data["freeShipping"],10000)

    def test_exact_authoritative_receipt_and_shipping_threshold(self):
        code,res=self.post_order()
        self.assertEqual(code,201)
        o=res["order"]
        self.assertEqual((o["subtotal"],o["shipping"],o["total"]),(9600,895,10495))
        self.assertEqual(o["items"][0]["lineTotal"],9600);self.assertEqual(o["status"],"pending")
        self.assertFalse(res["replayed"]);self.assertEqual(self.stock(),3)
        code,res=self.post_order("order-key-02",[item(),item("pebble-rest","sand")])
        self.assertEqual(code,201)
        self.assertEqual((res["order"]["subtotal"],res["order"]["shipping"],res["order"]["total"]),(11400,0,11400))

    def test_exact_free_shipping_boundary(self):
        # 42 + 22 + 18 + 18 = $100.00
        code,res=self.post_order(items=[item("settle-mat","sand"),item("frame-notebook","ink"),item("pebble-rest","sand",2)])
        self.assertEqual(code,201)
        self.assertEqual((res["order"]["subtotal"],res["order"]["shipping"],res["order"]["total"]),(10000,0,10000))

    def test_confirmation_and_reject_tampered_prices_or_pii(self):
        for payload in [
            {"key":"key-00001","items":[item()],"confirmed":False},
            {"key":"key-00001","items":[item()],"confirmed":"yes"},
            {"key":"key-00001","items":[dict(item(),price=1)],"confirmed":True},
            {"key":"key-00001","items":[item()],"confirmed":True,"total":1},
            {"key":"key-00001","items":[item()],"confirmed":True,"email":"fake@example.invalid"}
        ]:
            self.assertEqual(self.request("POST","/api/orders",payload)[0],400)
        self.assertEqual(self.stock(),4);self.assertEqual(self.orders(),[])

    def test_invalid_items_do_not_mutate(self):
        for lines in [[],[item(q=True)],[item(q=0)],[item(q=-1)],[item(q=1.2)],[item(vid="fake")],
                      [item(pid="unknown")],[item(),item()],[item(q="2")]]:
            self.assertEqual(self.post_order(items=lines)[0],400,lines)
        self.assertEqual(self.orders(),[]);self.assertEqual(self.stock(),4)

    def test_stock_failure_rolls_back_prior_deduction(self):
        # "arc-lamp" sorts first. The following sold-out line cannot be fulfilled.
        code,res=self.post_order(items=[item(q=2),item("orbit-cup","terra")])
        self.assertEqual(code,409);self.assertEqual(res["code"],"stock_changed")
        self.assertEqual(self.stock(),4);self.assertEqual(self.stock("orbit-cup","terra"),0)
        self.assertEqual(self.orders(),[])

    def test_idempotent_retry_and_different_payload_conflict(self):
        a=self.post_order(items=[item(),item("pebble-rest","sand")])
        b=self.post_order(items=[item("pebble-rest","sand"),item()])
        self.assertEqual((a[0],b[0]),(201,200))
        self.assertEqual(a[1]["order"],b[1]["order"]);self.assertTrue(b[1]["replayed"])
        self.assertEqual(self.post_order(items=[item(q=2)])[0],409)
        self.assertEqual(self.stock(),3);self.assertEqual(len(self.orders()),1)

    def test_concurrent_distinct_orders_cannot_oversell(self):
        bar=threading.Barrier(2)
        def buy(i):
            bar.wait(timeout=5);return self.post_order("race-key-"+str(i),[item(q=3)])
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(buy,[1,2]))
        self.assertEqual(sorted(r[0] for r in results),[201,409])
        self.assertEqual(self.stock(),1);self.assertEqual(len(self.orders()),1)
        with sqlite3.connect(self.db) as con:
            self.assertEqual(con.execute("SELECT MIN(stock) FROM inventory").fetchone()[0],0)

    def test_concurrent_same_key_charges_stock_once(self):
        bar=threading.Barrier(2)
        def buy(_):
            bar.wait(timeout=5);return self.post_order("same-req-01",[item(q=2)])
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            a,b=list(pool.map(buy,[1,2]))
        self.assertEqual(sorted([a[0],b[0]]),[200,201])
        self.assertEqual(a[1]["order"]["id"],b[1]["order"]["id"])
        self.assertEqual(self.stock(),2);self.assertEqual(len(self.orders()),1)

    def test_status_transitions_cancellation_restocks_once(self):
        o=self.post_order(items=[item(q=2)])[1]["order"];path="/api/orders/"+o["id"]+"/status"
        self.assertEqual(self.request("POST",path,{"status":"completed"})[0],409)
        self.assertEqual(self.request("POST",path,{"status":"packing"})[1]["order"]["status"],"packing")
        self.assertEqual(self.request("POST",path,{"status":"cancelled"})[1]["order"]["status"],"cancelled")
        self.assertEqual(self.stock(),4)
        self.assertEqual(self.request("POST",path,{"status":"cancelled"})[0],200)
        self.assertEqual(self.stock(),4)
        self.assertEqual(self.request("POST",path,{"status":"packing"})[0],409)
        self.assertEqual(self.post_order(items=[item(q=2)])[1]["order"]["status"],"cancelled")

    def test_completed_order_is_terminal_and_unknown_not_found(self):
        o=self.post_order()[1]["order"];path="/api/orders/"+o["id"]+"/status"
        self.assertEqual(self.request("POST",path,{"status":"packing"})[0],200)
        self.assertEqual(self.request("POST",path,{"status":"completed"})[0],200)
        self.assertEqual(self.request("POST",path,{"status":"cancelled"})[0],409)
        self.assertEqual(self.request("POST","/api/orders/SW-AAAAAAAAAAAAAAAA/status",{"status":"packing"})[0],404)
        self.assertEqual(self.stock(),3)

    def test_restart_persists_stock_orders_and_request_keys(self):
        o=self.post_order(items=[item(q=2)])[1]["order"]
        self.stop();self.start()
        self.assertEqual(self.stock(),2);self.assertEqual(self.orders(),[o])
        retry=self.post_order(items=[item(q=2)])
        self.assertEqual(retry[0],200);self.assertEqual(retry[1]["order"],o);self.assertEqual(self.stock(),2)

    def test_local_only_no_private_files_and_bad_methods(self):
        self.assertEqual(self.server.server_address[0],"127.0.0.1")
        self.assertEqual(self.request("GET","/api/catalog",headers={"Host":"example.invalid"})[0],403)
        self.assertEqual(self.request("POST","/api/orders",{},headers={"Origin":"https://example.invalid"})[0],403)
        for path in ["/data/stillwork.sqlite3","/server.py","/catalog.json","/assets/../server.py","/assets/%2e%2e/server.py","/README.md"]:
            self.assertEqual(self.request("GET",path)[0],404,path)
        self.assertEqual(self.request("DELETE","/api/catalog")[0],405)

    def test_malformed_json_and_content_type(self):
        for raw in ['{','{"key":"x","key":"y"}','{"items":NaN}']:
            self.assertEqual(self.request("POST","/api/orders",raw,raw=True)[0],400)
        self.assertEqual(self.request("POST","/api/orders",{},headers={"Content-Type":"text/plain"})[0],415)
        self.assertEqual(self.orders(),[])


if __name__=="__main__":unittest.main()
