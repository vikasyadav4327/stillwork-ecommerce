"""Public fictional Stillwork demo; explicit deployment mode only.

Uses the original server.py transaction functions with an isolated temporary
SQLite database per anonymous visitor. Not a real commerce/admin service.
"""
from __future__ import annotations
import argparse, contextlib, hashlib, hmac, json, mimetypes, os, re, secrets, sqlite3, tempfile, threading, time
from collections import deque
from dataclasses import dataclass, field
from http.cookies import SimpleCookie, CookieError
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, unquote
import server as core

ROOT=Path(__file__).resolve().parent
TOKEN=re.compile(r"[A-Za-z0-9_-]{43}")
DEMO_KEY=re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
HOST=re.compile(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?")
MAX_SESSIONS=50
SESSION_TTL=30*60
ABSOLUTE_TTL=2*60*60
SESSION_LIMIT=75
GLOBAL_LIMIT=500
NEW_LIMIT=20
ORDER_LIMIT=25
BODY_LIMIT=4096
Problem=core.Problem

def problem(status,code,message):raise Problem(status,code,message)

class Session:
    def __init__(self,db,now):
        self.db=db;self.csrf=secrets.token_urlsafe(32);self.created=now;self.last=now
        self.active=0;self.requests=deque();self.lock=threading.RLock()

class Sessions:
    def __init__(self,root,clock=time.monotonic,cap=MAX_SESSIONS,ttl=SESSION_TTL):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.clock=clock;self.cap=cap;self.ttl=ttl
        self.lock=threading.RLock();self.items={};self.global_events=deque();self.new_events=deque()
    @staticmethod
    def limited(events,now,limit):
        while events and events[0]<=now-60:events.popleft()
        if len(events)>=limit:problem(429,"demo_rate","This demo is busy. Wait a minute and retry.")
        events.append(now)
    def new_db(self):
        p=self.root/(secrets.token_hex(24)+".sqlite3")
        core.initialize(p);return p
    def discard(self,db):
        # Paths are generated locally only; never derived from input/header values.
        if db.parent!=self.root:return
        for suffix in ("","-wal","-shm","-journal"):
            with contextlib.suppress(FileNotFoundError):Path(str(db)+suffix).unlink()
    def prune(self,now):
        for key,s in list(self.items.items()):
            if not s.active and (now-s.last>=self.ttl or now-s.created>=ABSOLUTE_TTL):
                self.items.pop(key);self.discard(s.db)
    @contextlib.contextmanager
    def lease(self,token,create=False):
        with self.lock:
            now=self.clock();self.prune(now)
            self.limited(self.global_events,now,GLOBAL_LIMIT)
            s=self.items.get(token) if token and TOKEN.fullmatch(token) else None
            new=False
            if s is not None and (now-s.last>=self.ttl or now-s.created>=ABSOLUTE_TTL):s=None
            if s is None:
                if not create:problem(403,"demo_session","Demo workspace expired. Reload to start a fresh fictional workspace.")
                if len(self.items)>=self.cap:problem(503,"demo_full","All demo workspaces are busy. Try again later.")
                self.limited(self.new_events,now,NEW_LIMIT)
                token=secrets.token_urlsafe(32);s=Session(self.new_db(),now);self.items[token]=s;new=True
            self.limited(s.requests,now,SESSION_LIMIT)
            s.active+=1;s.last=now
        try:
            with s.lock:yield token,s,new
        finally:
            with self.lock:s.active-=1;s.last=self.clock()
    def reset(self,s):
        old=s.db;s.db=self.new_db();self.discard(old)

class BoundedServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,*a,**kw):
        self.slots=threading.BoundedSemaphore(20);super().__init__(*a,**kw)
    def process_request(self,request,client_address):
        if not self.slots.acquire(blocking=False):
            with contextlib.suppress(OSError):
                request.sendall(b"HTTP/1.0 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            self.shutdown_request(request);return
        try:super().process_request(request,client_address)
        except BaseException:self.slots.release();raise
    def process_request_thread(self,*a):
        try:super().process_request_thread(*a)
        finally:self.slots.release()

class HostedHandler(core.Handler):
    server_version="StillworkPortfolioDemo/1"
    def log_message(self,*args):pass
    def send_response(self,code,message=None):
        super().send_response(code,message)
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        if self.server.secure:self.send_header("Strict-Transport-Security","max-age=86400")
        if getattr(self,"set_cookie",None):self.send_header("Set-Cookie",self.set_cookie)
    def host_guard(self):
        if self.headers.get_all("Host",[])!=[self.server.expected_host]:problem(403,"demo_host","Use the configured demo host.")
        origins=self.headers.get_all("Origin",[])
        if len(origins)>1 or (origins and origins[0]!=self.server.expected_origin):
            problem(403,"demo_origin","Cross-origin demo requests are blocked.")
        if self.command=="POST" and origins!=[self.server.expected_origin]:
            problem(403,"demo_origin","Same-origin confirmation is required.")
        if self.headers.get("Sec-Fetch-Site") in {"cross-site","same-site"} and self.path.startswith("/api/"):
            problem(403,"demo_origin","Cross-site demo requests are blocked.")
    def cookie_token(self):
        try:
            c=SimpleCookie();c.load(self.headers.get("Cookie",""))
            item=c.get(self.server.cookie_name)
            return item.value if item and TOKEN.fullmatch(item.value) else None
        except CookieError:return None
    def require_csrf(self,s):
        values=self.headers.get_all("X-Demo-CSRF",[])
        if len(values)!=1 or not TOKEN.fullmatch(values[0]) or not hmac.compare_digest(values[0],s.csrf):
            problem(403,"demo_csrf","Reload the demo before retrying.")
    def payload(self):
        vals=self.headers.get_all("Content-Length",[])
        if len(vals)==1 and re.fullmatch("[0-9]{1,10}",vals[0]) and int(vals[0])>BODY_LIMIT:
            problem(413,"invalid_body","Demo request is too large.")
        return super().payload()
    def own_static(self,path):
        mapping={"/":"index.html","/index.html":"index.html","/ops":"ops.html","/ops.html":"ops.html",
                 "/app.js":"app.js","/ops.js":"ops.js","/hosted-api.js":"hosted-api.js","/hosted.css":"hosted.css"}
        if path in mapping:
            p=ROOT/"hosted"/mapping[path];body=p.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type",mimetypes.guess_type(p.name)[0] or "application/octet-stream")
            self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-cache")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
            self.end_headers()
            if self.command!="HEAD":self.wfile.write(body)
        elif path in {"/store-core.js","/styles.css"} or path.startswith("/assets/"):super().static(path)
        else:problem(404,"not_found","Page not found.")
    def dispatch(self):
        self.set_cookie=None
        try:
            path=unquote(urlsplit(self.path).path)
            # Render health check: constant response, no cookie/database/private data.
            if path=="/healthz" and self.command in {"GET","HEAD"}:return self.send_json(200,{"ok":True})
            self.host_guard()
            if self.command not in {"GET","POST","HEAD"}:problem(405,"method_not_allowed","Method not allowed.")
            if not path.startswith("/api/"):
                if self.command not in {"GET","HEAD"}:problem(405,"method_not_allowed","Method not allowed.")
                return self.own_static(path)
            if self.command=="HEAD":problem(405,"method_not_allowed","Method not allowed.")
            create=self.command=="GET" and path=="/api/session"
            with self.server.sessions.lease(self.cookie_token(),create) as (token,s,new):
                if new:
                    secure="; Secure" if self.server.secure else ""
                    self.set_cookie=f"{self.server.cookie_name}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={ABSOLUTE_TTL}{secure}"
                if create:return self.send_json(200,{"csrfToken":s.csrf,"fresh":new,"scope":"fictional ephemeral demo"})
                if self.command=="GET":
                    if path=="/api/catalog":return self.send_json(200,core.catalog(s.db))
                    if path=="/api/orders":return self.send_json(200,core.list_orders(s.db))
                if self.command=="POST":
                    self.require_csrf(s)
                    if path=="/api/reset":
                        if self.payload()!={}:problem(400,"invalid_reset","Reset requires an empty object.")
                        self.server.sessions.reset(s);return self.send_json(200,{"reset":True})
                    if path=="/api/orders":
                        body=self.payload()
                        # Validate before local quota query; only fictional fields accepted.
                        key,_,_=core.parse_order(body)
                        if not DEMO_KEY.fullmatch(key):problem(400,"invalid_key","Use the browser-generated demo request identifier.")
                        con=core.connect(s.db)
                        try:
                            existing=con.execute("SELECT 1 FROM orders WHERE request_key=?",(key,)).fetchone()
                            count=con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
                        finally:con.close()
                        if not existing and count>=ORDER_LIMIT:problem(409,"demo_limit","Demo order limit reached. Reset your fictional workspace.")
                        status,data=core.create_order(s.db,body);return self.send_json(status,data)
                    match=re.fullmatch(r"/api/orders/(SW-[A-F0-9]{16})/status",path)
                    if match:return self.send_json(200,core.change_status(s.db,match.group(1),self.payload()))
                problem(404,"not_found","Demo action not found.")
        except Problem as e:self.send_json(e.status,{"error":e.message,"code":e.code})
        except sqlite3.Error:self.send_json(503,{"error":"Demo data is temporarily unavailable.","code":"demo_unavailable"})
        except (BrokenPipeError,ConnectionResetError):pass
        except (OSError,ValueError):self.send_json(400,{"error":"Invalid demo request.","code":"demo_invalid"})
    do_GET=do_HEAD=do_POST=do_PUT=do_DELETE=do_OPTIONS=dispatch

def make_hosted_server(root,port=0,*,deployment=False,expected_host=None,session_options=None):
    if deployment:
        if not expected_host or not HOST.fullmatch(expected_host):raise ValueError("Set a valid DEMO_HOST or RENDER_EXTERNAL_HOSTNAME.")
        bind="0.0.0.0"
    else:bind="127.0.0.1"
    srv=BoundedServer((bind,port),HostedHandler);srv.secure=deployment
    srv.expected_host=expected_host if deployment else f"127.0.0.1:{srv.server_port}"
    srv.expected_origin=("https://" if deployment else "http://")+srv.expected_host
    srv.cookie_name="__Host-stillwork_demo" if deployment else "stillwork_demo_test"
    srv.sessions=Sessions(root,**(session_options or {}));return srv

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True);mode.add_argument("--render",action="store_true");mode.add_argument("--local-test",action="store_true")
    parser.add_argument("--port",type=int,default=None)
    a=parser.parse_args();port=a.port if a.port is not None else int(os.getenv("PORT","10000" if a.render else "8081"))
    host=os.getenv("DEMO_HOST") or os.getenv("RENDER_EXTERNAL_HOSTNAME")
    with tempfile.TemporaryDirectory(prefix="stillwork_demo_") as root:
        with make_hosted_server(root,port,deployment=a.render,expected_host=host) as srv:
            print(f"Stillwork fictional backend preview: {srv.expected_origin}",flush=True)
            try:srv.serve_forever()
            except KeyboardInterrupt:pass

if __name__=="__main__":main()
