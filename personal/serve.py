# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Start the personal loopback UI. No inference until an explicit button press."""
import json
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from local_ai import select


def server(html, resolver=select):
    token = secrets.token_urlsafe(32)
    content = html.replace("__LOCAL_TOKEN__", token).encode()
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, body=b"", kind="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind+"; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host")!=host or self.path!="/":
                return self.reply(404)
            self.reply(200,content,"text/html")

        def do_POST(self):
            if (self.path not in ("/select","/shutdown") or self.headers.get("Host")!=host or
                self.headers.get("Origin")!="http://"+host or
                self.headers.get("X-Bunri")!=token or
                self.headers.get_content_type()!="application/json"):
                return self.reply(403)
            if self.path=="/shutdown":
                self.reply(200,b"{}")
                threading.Thread(target=self.server.shutdown,daemon=True).start()
                return
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=4096:
                    return self.reply(413)
                arg=json.loads(self.rfile.read(n))
                if type(arg)!=dict or set(arg)!={"q","district","label"} or any(type(x)!=str for x in arg.values()):
                    return self.reply(400)
            except ValueError:
                return self.reply(400)
            if not lock.acquire(False):
                return self.reply(409)
            try:
                data=resolver(**arg)
            finally:
                lock.release()
            self.reply(200,json.dumps(data).encode())

    httpd=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    host="127.0.0.1:"+str(httpd.server_port)
    return httpd


if __name__=="__main__":
    html=Path(__file__).with_name("bunridang.html").read_text(encoding="utf-8")
    with server(html) as httpd:
        webbrowser.open("http://127.0.0.1:"+str(httpd.server_port)+"/")
        httpd.serve_forever()
