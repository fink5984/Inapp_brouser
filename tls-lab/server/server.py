from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import ssl, threading

ROOT = Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body=b"<!doctype html><html><head><title>TLS LAB OK</title></head><body>Authenticated lab page</body></html>"
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

servers=[]
try:
    for port,name in enumerate(("valid","unknown","expired","wrong-host"),8443):
        s=ThreadingHTTPServer(("127.0.0.1",port),Handler)
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(ROOT/"certs"/(name+".pem"),ROOT/"certs"/(name+".key"))
        s.socket=ctx.wrap_socket(s.socket,server_side=True)
        servers.append(s)
        threading.Thread(target=s.serve_forever,daemon=True).start()
        print(f"Local test {name}: 127.0.0.1:{port}",flush=True)
    threading.Event().wait()
except KeyboardInterrupt:
    pass
finally:
    for s in servers:
        s.shutdown()
        s.server_close()
