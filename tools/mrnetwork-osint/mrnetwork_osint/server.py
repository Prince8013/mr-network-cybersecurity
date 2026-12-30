"""سيرفر محلي صغير (stdlib بس) بواجهة عربية RTL ونتائج لايف عبر SSE."""
import csv, io, json, os, queue, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from . import config as config_mod, registry
from . import adapters

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
JOBS = {}
LOCK = threading.Lock()
CFG = config_mod.load()
SEM = threading.Semaphore(int(CFG["limits"]["max_concurrent_scans"]))


def _new_job(tool, value, opts):
    jid = "%x%x" % (int(time.time() * 1000), threading.get_ident() % 100000)
    job = {"id": jid, "tool": tool, "value": value, "opts": opts, "events": [],
           "results": [], "done": False, "error": "", "cond": threading.Condition()}
    with LOCK:
        JOBS[jid] = job
        if len(JOBS) > 200:
            for k in list(JOBS)[:100]:
                JOBS.pop(k, None)
    return job


def _emit(job, kind, payload):
    with job["cond"]:
        ev = {"kind": kind, "data": payload, "t": time.time()}
        if kind == "result":
            job["results"].append(payload)
        job["events"].append(ev)
        job["cond"].notify_all()


def _worker(job):
    with SEM:
        try:
            adapters.run(job["tool"], job["value"], job["opts"],
                         lambda k, p: _emit(job, k, p), CFG)
        except adapters.Unavailable as e:
            job["error"] = str(e)
            _emit(job, "error", {"text": str(e)})
        except Exception as e:
            job["error"] = "%s: %s" % (e.__class__.__name__, e)
            _emit(job, "error", {"text": job["error"]})
        finally:
            job["done"] = True
            _emit(job, "done", {"found": len(job["results"]), "error": job["error"]})


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        p, q = u.path, parse_qs(u.query)
        if p == "/api/status":
            return self._send(200, {"tools": adapters.status(CFG), "limits": CFG["limits"],
                                    "version": __import__("mrnetwork_osint").__version__})
        if p == "/api/stream":
            return self._stream(q.get("id", [""])[0])
        if p == "/api/export":
            return self._export(q.get("id", [""])[0], (q.get("fmt", ["json"])[0]))
        if p in ("/", "/index.html"):
            return self._file(os.path.join(WEB, "index.html"), "text/html; charset=utf-8")
        fn = os.path.normpath(os.path.join(WEB, p.lstrip("/")))
        if fn.startswith(WEB) and os.path.isfile(fn):
            ctype = {"js": "application/javascript; charset=utf-8", "css": "text/css; charset=utf-8",
                     "html": "text/html; charset=utf-8", "json": "application/json"}.get(fn.rsplit(".", 1)[-1], "application/octet-stream")
            return self._file(fn, ctype)
        self._send(404, {"error": "not found"})

    def _file(self, path, ctype):
        if not os.path.isfile(path):
            return self._send(404, {"error": "missing " + os.path.basename(path)})
        with open(path, "rb") as f:
            self._send(200, f.read(), ctype)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path != "/api/scan":
            return self._send(404, {"error": "not found"})
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._send(400, {"error": "JSON غير صالح"})
        tool = body.get("tool", "")
        value = (body.get("value") or "").strip()
        if tool not in registry.TOOLS:
            return self._send(400, {"error": "أداة غير معروفة"})
        if tool != "otinstaller" and not value:
            return self._send(400, {"error": "اكتب قيمة للفحص"})
        job = _new_job(tool, value, body.get("opts") or {})
        threading.Thread(target=_worker, args=(job,), daemon=True).start()
        self._send(200, {"id": job["id"]})

    def _stream(self, jid):
        job = JOBS.get(jid)
        if not job:
            return self._send(404, {"error": "مهمة غير موجودة"})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        i = 0
        try:
            while True:
                with job["cond"]:
                    if i >= len(job["events"]) and not job["done"]:
                        job["cond"].wait(15)
                    batch = job["events"][i:]
                    i += len(batch)
                    finished = job["done"]
                for ev in batch:
                    self.wfile.write(("data: " + json.dumps(ev, ensure_ascii=False) + "\n\n").encode("utf-8"))
                if not batch:
                    self.wfile.write(b": ping\n\n".encode("utf-8"))
                self.wfile.flush()
                if finished and i >= len(job["events"]):
                    break
        except (BrokenPipeError, ConnectionResetError):
            return

    def _export(self, jid, fmt):
        job = JOBS.get(jid)
        if not job:
            return self._send(404, {"error": "مهمة غير موجودة"})
        rows = job["results"]
        if fmt == "csv":
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["site", "url", "found", "category"])
            for r in rows:
                w.writerow([r.get("site", ""), r.get("url", ""), r.get("found", ""), r.get("category", "")])
            return self._send(200, "\ufeff" + buf.getvalue(), "text/csv; charset=utf-8",
                              {"Content-Disposition": 'attachment; filename="mrnetwork-osint-%s.csv"' % job["tool"]})
        return self._send(200, {"tool": job["tool"], "value": job["value"], "count": len(rows),
                                "results": rows, "error": job["error"]},
                          extra={"Content-Disposition": 'attachment; filename="mrnetwork-osint-%s.json"' % job["tool"]})


def serve(host=None, port=None, open_browser=None):
    host = host or CFG["server"]["host"]
    port = int(port or CFG["server"]["port"])
    open_browser = CFG["server"]["auto_open"] if open_browser is None else open_browser
    srv = ThreadingHTTPServer((host, port), Handler)
    url = "http://%s:%d/" % (host, port)
    print("واجهة Mr Network OSINT شغالة على: " + url)
    print("اقفل النافذة أو اضغط Ctrl+C عشان توقف.")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nتم الإيقاف.")
    finally:
        srv.server_close()
