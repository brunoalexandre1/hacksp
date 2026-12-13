import json, os, re, sys, traceback
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from database import conn
from core import operar, desfazer, estado, Err
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static"))
# Permite que a página aberta pelo Live Server do VS Code (outra porta) fale com esta API, mas só a partir da própria máquina.
ORIGEM_OK = re.compile(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$")
MIME = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}
class H(BaseHTTPRequestHandler):
    def _cors(self):
        o = self.headers.get("Origin") or ""
        if ORIGEM_OK.match(o): self.send_header("Access-Control-Allow-Origin", o); self.send_header("Vary", "Origin")
    def _j(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self._cors(); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS"); self.send_header("Access-Control-Allow-Headers", "Content-Type"); self.send_header("Content-Length", "0"); self.end_headers()
    def do_GET(self):
        try:
            if self.path.split("?")[0] == "/api/state": return self._j(200, estado(conn()))
            p = "index.html" if self.path.split("?")[0] == "/" else self.path.split("?")[0].lstrip("/")
            f = os.path.abspath(os.path.join(ROOT, p))
            if not f.startswith(ROOT + os.sep) or not os.path.isfile(f): return self._j(404, {"erro": "Não encontrado"})
            b = open(f, "rb").read(); self.send_response(200); self.send_header("Content-Type", MIME.get(os.path.splitext(f)[1], "application/octet-stream"))
            self.send_header("Cache-Control", "no-cache"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        except Exception: traceback.print_exc(); self._j(500, {"erro": "Erro interno ao ler os dados."})
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 100_000: return self._j(413, {"erro": "Requisição grande demais."})
            d = json.loads(self.rfile.read(n) or "{}")
            if not isinstance(d, dict): raise Err("Dados inválidos.")
            c = conn()
            if self.path == "/api/op": operar(c, d)
            elif self.path == "/api/undo":
                try: hid = int(d.get("id"))
                except (TypeError, ValueError): raise Err("Identificador inválido.")
                desfazer(c, hid)
            else: return self._j(404, {"erro": "Rota inexistente"})
            self._j(200, estado(c))
        except Err as e: self._j(400, {"erro": str(e)})
        except json.JSONDecodeError: self._j(400, {"erro": "Dados inválidos."})
        except Exception: traceback.print_exc(); self._j(500, {"erro": "Erro interno. A operação não foi aplicada."})
    def log_message(self, *a): pass
if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    conn(); print(f"Gestor de Recursos Hospitalar em http://localhost:{porta}"); ThreadingHTTPServer(("127.0.0.1", porta), H).serve_forever()
