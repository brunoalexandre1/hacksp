import json, os, sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from database import conn
from core import operar, desfazer, estado, Err
ROOT = os.path.join(os.path.dirname(__file__), "static")
MIME = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript"}
class H(BaseHTTPRequestHandler):
    def _j(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/api/state":
            c = conn(); return self._j(200, estado(c))
        p = "index.html" if self.path == "/" else self.path.lstrip("/").split("?")[0]
        f = os.path.abspath(os.path.join(ROOT, p))
        if not f.startswith(ROOT) or not os.path.isfile(f): return self._j(404, {"erro": "Não encontrado"})
        b = open(f, "rb").read(); self.send_response(200); self.send_header("Content-Type", MIME.get(os.path.splitext(f)[1], "application/octet-stream"))
        self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}"); c = conn()
        try:
            if self.path == "/api/op": operar(c, d)
            elif self.path == "/api/undo": desfazer(c, int(d.get("id")))
            else: return self._j(404, {"erro": "Rota inexistente"})
            self._j(200, estado(c))
        except Err as e: self._j(400, {"erro": str(e)})
    def log_message(self, *a): pass
if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Gestor de Recursos Hospitalar em http://localhost:{porta}"); conn(); ThreadingHTTPServer(("127.0.0.1", porta), H).serve_forever()
