"""Stillwork's fictional, loopback-only store. Standard-library Python and SQLite."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit, unquote
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
PRODUCTS = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
SHIPPING, FREE_SHIPPING = 895, 10000  # USD cents
MAX_BODY = 32768
KEY = re.compile(r"[A-Za-z0-9_-]{8,128}")
ORDER_ID = re.compile(r"SW-[A-F0-9]{16}")
STATUSES = {"pending", "packing", "completed", "cancelled"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS inventory (
  product_id TEXT NOT NULL, variant_id TEXT NOT NULL, stock INTEGER NOT NULL CHECK(stock >= 0),
  PRIMARY KEY(product_id, variant_id)
);
CREATE TABLE IF NOT EXISTS orders (
  id TEXT PRIMARY KEY, request_key TEXT NOT NULL UNIQUE, fingerprint TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('pending','packing','completed','cancelled')),
  created_at TEXT NOT NULL,
  subtotal INTEGER NOT NULL CHECK(subtotal >= 0),
  shipping INTEGER NOT NULL CHECK(shipping >= 0),
  total INTEGER NOT NULL CHECK(total = subtotal + shipping)
);
CREATE TABLE IF NOT EXISTS order_lines (
  order_id TEXT NOT NULL REFERENCES orders(id), product_id TEXT NOT NULL, variant_id TEXT NOT NULL,
  product_name TEXT NOT NULL, variant_name TEXT NOT NULL,
  quantity INTEGER NOT NULL CHECK(quantity > 0), unit_price INTEGER NOT NULL CHECK(unit_price >= 0),
  PRIMARY KEY(order_id,product_id,variant_id)
);
"""
BY_ID = {p["id"]: p for p in PRODUCTS}
VARIANTS = {(p["id"],v["id"]):v for p in PRODUCTS for v in p["variants"]}


class Problem(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def connect(db):
    con=sqlite3.connect(db, timeout=15)
    con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def initialize(db):
    con=connect(db)
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)
        con.executemany("INSERT OR IGNORE INTO inventory VALUES (?,?,?)",[
            (p["id"],v["id"],v["stock"]) for p in PRODUCTS for v in p["variants"]])
        con.commit()
    finally: con.close()


def catalog(db):
    con=connect(db)
    try:
        stock={(r["product_id"],r["variant_id"]):r["stock"] for r in con.execute("SELECT * FROM inventory")}
    finally: con.close()
    return {"products":[{**p,"variants":[{**v,"stock":stock[(p["id"],v["id"])]} for v in p["variants"]]} for p in PRODUCTS],
            "freeShipping":FREE_SHIPPING,"shipping":SHIPPING,"currency":"USD"}


def receipt(con, order):
    lines=con.execute("SELECT * FROM order_lines WHERE order_id=? ORDER BY product_id,variant_id",(order["id"],))
    return {"id":order["id"],"key":order["request_key"],"status":order["status"],"createdAt":order["created_at"],
        "items":[{"productId":l["product_id"],"variantId":l["variant_id"],"quantity":l["quantity"],
                  "productName":l["product_name"],"variantName":l["variant_name"],"unitPrice":l["unit_price"],
                  "lineTotal":l["unit_price"]*l["quantity"]} for l in lines],
        "subtotal":order["subtotal"],"shipping":order["shipping"],"total":order["total"],"currency":"USD"}


def list_orders(db):
    con=connect(db)
    try: return {"orders":[receipt(con,r) for r in con.execute("SELECT * FROM orders ORDER BY created_at DESC,id DESC")]}
    finally: con.close()


def parse_order(payload):
    if type(payload) is not dict or set(payload)!={"key","items","confirmed"}:
        raise Problem(400,"invalid_order","Only key, items and explicit confirmation are accepted. Do not enter personal or payment information.")
    if payload["confirmed"] is not True:
        raise Problem(400,"confirmation_required","Confirm this fictional, no-payment order.")
    if not isinstance(payload["key"],str) or not KEY.fullmatch(payload["key"]):
        raise Problem(400,"invalid_key","Use an 8–128 character request key.")
    items=payload["items"]
    if type(items) is not list or not 1 <= len(items) <= len(VARIANTS):
        raise Problem(400,"invalid_items","Choose at least one catalog item.")
    normalized=[]
    seen=set()
    for item in items:
        if type(item) is not dict or set(item)!={"productId","variantId","quantity"}:
            raise Problem(400,"invalid_item","Each item must contain only productId, variantId and quantity.")
        pid,vid,q=item["productId"],item["variantId"],item["quantity"]
        if not isinstance(pid,str) or not isinstance(vid,str) or (pid,vid) not in VARIANTS:
            raise Problem(400,"invalid_variant","An item is no longer in the catalog.")
        if type(q) is not int or not 1<=q<=100:
            raise Problem(400,"invalid_quantity","Quantity must be a whole number from 1 to 100.")
        if (pid,vid) in seen:
            raise Problem(400,"duplicate_line","Combine duplicate variant lines before checkout.")
        seen.add((pid,vid))
        normalized.append((pid,vid,q))
    normalized.sort()
    fingerprint=hashlib.sha256(json.dumps(normalized,separators=(",",":")).encode()).hexdigest()
    return payload["key"],normalized,fingerprint


def create_order(db,payload):
    key,items,fingerprint=parse_order(payload)
    con=connect(db)
    try:
        # SQLite serializes inventory checks, deductions and receipt writes.
        con.execute("BEGIN IMMEDIATE")
        existing=con.execute("SELECT * FROM orders WHERE request_key=?",(key,)).fetchone()
        if existing:
            if existing["fingerprint"]!=fingerprint:
                raise Problem(409,"key_conflict","This request key belongs to a different order. Review your cart.")
            result=receipt(con,existing)
            con.commit()
            return 200,{"order":result,"replayed":True}
        for pid,vid,q in items:
            # Conditional write is authoritative even if another tab's stock is stale.
            n=con.execute("UPDATE inventory SET stock=stock-? WHERE product_id=? AND variant_id=? AND stock>=?",(q,pid,vid,q)).rowcount
            if n!=1:
                raise Problem(409,"stock_changed",f"Not enough {BY_ID[pid]['name']} ({VARIANTS[(pid,vid)]['name']}) in stock. Refresh your bag.")
        subtotal=sum(BY_ID[pid]["price"]*q for pid,vid,q in items)
        shipping=0 if subtotal>=FREE_SHIPPING else SHIPPING
        oid="SW-"+uuid4().hex[:16].upper()
        created=datetime.now(timezone.utc).isoformat(timespec="seconds")
        con.execute("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?)",(oid,key,fingerprint,"pending",created,subtotal,shipping,subtotal+shipping))
        con.executemany("INSERT INTO order_lines VALUES (?,?,?,?,?,?,?)",[
            (oid,pid,vid,BY_ID[pid]["name"],VARIANTS[(pid,vid)]["name"],q,BY_ID[pid]["price"]) for pid,vid,q in items])
        result=receipt(con,con.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone())
        con.commit()
        return 201,{"order":result,"replayed":False}
    except BaseException:
        con.rollback()
        raise
    finally: con.close()


def change_status(db,oid,payload):
    if type(payload) is not dict or set(payload)!={"status"} or not isinstance(payload["status"],str) or payload["status"] not in STATUSES:
        raise Problem(400,"invalid_status","Choose a supported order status.")
    target=payload["status"]
    con=connect(db)
    try:
        con.execute("BEGIN IMMEDIATE")
        order=con.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
        if order is None: raise Problem(404,"not_found","Demo order not found.")
        old=order["status"]
        if target!=old:
            allowed={"pending":{"packing","cancelled"},"packing":{"completed","cancelled"},"completed":set(),"cancelled":set()}
            if target not in allowed[old]:
                raise Problem(409,"status_conflict",f"Cannot change a {old} order to {target}.")
            if target=="cancelled":
                for l in con.execute("SELECT * FROM order_lines WHERE order_id=?",(oid,)):
                    con.execute("UPDATE inventory SET stock=stock+? WHERE product_id=? AND variant_id=?",
                                (l["quantity"],l["product_id"],l["variant_id"]))
            con.execute("UPDATE orders SET status=? WHERE id=?",(target,oid))
        result=receipt(con,con.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone())
        con.commit()
        return {"order":result}
    except BaseException:
        con.rollback()
        raise
    finally: con.close()


class Handler(BaseHTTPRequestHandler):
    server_version="StillworkDemo/3.0"
    timeout=5  # Bound incomplete local requests; no public deployment.
    def log_message(self,fmt,*args):
        if not getattr(self.server,"quiet",False): super().log_message(fmt,*args)

    def send_json(self,status,payload):
        body=json.dumps(payload,ensure_ascii=False,separators=(",",":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        if self.command!="HEAD": self.wfile.write(body)

    def guard(self):
        # Reject unexpected Host/Origin to limit DNS-rebinding and cross-site POSTs.
        port=self.server.server_port
        allowed={f"127.0.0.1:{port}",f"localhost:{port}"}
        if port==80: allowed.update({"127.0.0.1","localhost"})
        if self.headers.get("Host") not in allowed:
            raise Problem(403,"local_only","This demo is local only.")
        origin=self.headers.get("Origin")
        if origin is not None and origin not in {"http://"+host for host in allowed}:
            raise Problem(403,"local_only","Cross-origin requests are not allowed.")

    def payload(self):
        if self.headers.get_content_type()!="application/json":
            raise Problem(415,"invalid_content_type","Send JSON only.")
        lengths=self.headers.get_all("Content-Length",[])
        if self.headers.get("Transfer-Encoding") is not None:
            raise Problem(400,"invalid_body","Transfer encoding is not supported.")
        if not lengths: raise Problem(400,"invalid_body","A JSON body is required.")
        if len(lengths)!=1 or not re.fullmatch(r"[0-9]{1,10}",lengths[0]):
            raise Problem(400,"invalid_body","Invalid content length.")
        length=int(lengths[0])
        if not 1<=length<=MAX_BODY: raise Problem(413,"invalid_body","Request is empty or too large.")
        try:
            def no_duplicate_keys(pairs):
                data={}
                for k,v in pairs:
                    if k in data: raise ValueError("duplicate JSON key")
                    data[k]=v
                return data
            raw=self.rfile.read(length)
            if len(raw)!=length: raise ValueError("Incomplete body")
            return json.loads(raw.decode("utf-8"),object_pairs_hook=no_duplicate_keys,
                              parse_constant=lambda s: (_ for _ in ()).throw(ValueError("invalid JSON number")))
        except TimeoutError:
            raise Problem(408,"invalid_body","Request body timed out.")
        except (UnicodeDecodeError,ValueError,RecursionError):
            raise Problem(400,"invalid_json","Request contains invalid JSON.")

    def static(self,path):
        allowed={"/":"index.html","/index.html":"index.html","/app.js":"app.js","/store-core.js":"store-core.js",
                 "/styles.css":"styles.css","/ops":"ops.html","/ops.html":"ops.html","/ops.js":"ops.js"}
        rel=allowed.get(path)
        # Only non-private image/font/CSS/JS assets; no database, code or test data.
        if rel is None and path.startswith("/assets/"):
            rel=path[1:]
            parts=Path(rel).parts
            if any(p.startswith(".") or p==".." for p in parts) or Path(rel).suffix.lower() not in {
                    ".png",".jpg",".jpeg",".webp",".avif",".svg",".ico",".woff",".woff2",".css",".js"}:
                rel=None
        if not rel: raise Problem(404,"not_found","Page not found.")
        p=(ROOT/rel).resolve()
        if not p.is_relative_to(ROOT) or not p.is_file(): raise Problem(404,"not_found","Page not found.")
        if rel.startswith("assets/") and not p.is_relative_to((ROOT/"assets").resolve()): raise Problem(404,"not_found","Page not found.")
        body=p.read_bytes()
        content=mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type",content)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-cache")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        self.end_headers()
        if self.command!="HEAD": self.wfile.write(body)

    def dispatch(self):
        try:
            self.guard()
            path=unquote(urlsplit(self.path).path)
            if self.command in {"GET","HEAD"}:
                if path=="/api/catalog": self.send_json(200,catalog(self.server.db))
                elif path=="/api/orders": self.send_json(200,list_orders(self.server.db))
                else: self.static(path)
            elif self.command=="POST":
                if path=="/api/orders":
                    status,result=create_order(self.server.db,self.payload())
                    self.send_json(status,result)
                else:
                    match=re.fullmatch(r"/api/orders/(SW-[A-F0-9]{16})/status",path)
                    if not match: raise Problem(404,"not_found","Page not found.")
                    self.send_json(200,change_status(self.server.db,match.group(1),self.payload()))
            else: raise Problem(405,"method_not_allowed","Method not allowed.")
        except Problem as e:
            self.send_json(e.status,{"error":e.message,"code":e.code})
        except sqlite3.Error:
            self.send_json(503,{"error":"The local database is busy or unavailable. Try again with the same request key.","code":"database_unavailable"})
        except (BrokenPipeError,ConnectionResetError): pass
        except OSError:
            self.send_json(500,{"error":"Local resource unavailable.","code":"resource_unavailable"})
    do_GET=do_HEAD=do_POST=do_PUT=do_DELETE=do_OPTIONS=dispatch


def make_server(db,port=8000,quiet=False):
    db=Path(db).resolve()
    db.parent.mkdir(parents=True,exist_ok=True)
    initialize(db)
    httpd=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    httpd.db=db
    httpd.quiet=quiet
    return httpd


def main():
    parser=argparse.ArgumentParser(description="Run Stillwork fictional order demo on loopback only.")
    parser.add_argument("--port",type=int,default=8000)
    parser.add_argument("--db",type=Path,default=ROOT/"data"/"stillwork.sqlite3")
    args=parser.parse_args()
    with make_server(args.db,args.port) as server:
        print(f"Stillwork demo: http://127.0.0.1:{server.server_port} (Ctrl+C to stop)",flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=="__main__": main()
