#!/usr/bin/env python3
"""Zing API tester: serves index.html and proxies requests to Zing hosts (Zing only allows CORS from zingmp3.vn).
Run:  python3 server.py   then open http://localhost:8765
"""
import gzip, http.server, json, os, socketserver, time, urllib.parse, urllib.request, uuid, zlib

PORT = int(os.environ.get("PORT", "8765"))
NCT_HOSTS = {"graph.nhaccuatui.com"}
ALLOWED = {"mp3.zing.vn", "ac.mp3.zing.vn", "api.mp3.zing.vn", "zingmp3.vn"} | NCT_HOSTS
HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
NCT_DEVICE = str(uuid.uuid4())


def nct_request(url, headers):
    """NhacCuaTui graph API: needs a ?timestamp= param and x-nct-* headers, like its web client sends."""
    t = str(int(time.time() * 1000))
    parts = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    if not any(k == "timestamp" for k, _ in query):
        query.append(("timestamp", t))
    url = urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))
    headers = {**headers, "Referer": "https://www.nhaccuatui.com/", "Origin": "https://www.nhaccuatui.com",
               "x-nct-deviceid": NCT_DEVICE, "X-nct-uuid": NCT_DEVICE, "x-nct-time": t, "timestamp": t,
               "x-nct-language": "vi", "X-nct-os": "web", "X-nct-userid": "0", "X-nct-version": "1"}
    return url, headers


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=HERE, **k)

    def do_GET(self):
        if self.path.startswith("/proxy?"):
            return self.proxy()
        return super().do_GET()

    def proxy(self):
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        url = (q.get("url") or [""])[0]
        host = urllib.parse.urlsplit(url).hostname or ""
        if urllib.parse.urlsplit(url).scheme not in ("http", "https") or host not in ALLOWED:
            return self.reply(400, {"proxy_error": f"host not allowed: {host}", "allowed": sorted(ALLOWED)})
        headers = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate", "Referer": "https://mp3.zing.vn/"}
        if host in NCT_HOSTS:
            url, headers = nct_request(url, headers)
        req = urllib.request.Request(url, headers=headers)
        opener = urllib.request.build_opener(NoRedirect)
        try:
            resp = opener.open(req, timeout=20)
            status, headers, body = resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            status, headers, body = e.code, e.headers, e.read()
        except Exception as e:
            return self.reply(502, {"proxy_error": str(e)})
        enc = (headers.get("Content-Encoding") or "").lower()
        try:
            if enc == "gzip":
                body = gzip.decompress(body)
            elif enc == "deflate":
                body = zlib.decompress(body)
        except Exception:
            pass
        meta = {"status": status, "content_type": headers.get("Content-Type"),
                "location": headers.get("Location"), "size": len(body)}
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("X-Upstream", json.dumps(meta))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def reply(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


if __name__ == "__main__":
    with Server(("127.0.0.1", PORT), Handler) as s:
        print(f"Zing tester: http://localhost:{PORT}")
        s.serve_forever()
