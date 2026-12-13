import sys, os, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from database import conn
from core import operar, desfazer, estado, Err, energia
class T(unittest.TestCase):
    def setUp(self): self.p = tempfile.mktemp(suffix=".sqlite"); self.c = conn(self.p)
    def op(self, **k): operar(self.c, k)
    def test_pessoas(self):
        self.op(kind="pessoas", qtd=4); self.assertEqual(estado(self.c)["habitantes"], 4)
        for q in (-1, 2.5): self.assertRaises(Err, self.op, kind="pessoas", qtd=q)
    def test_agua_media_dias(self):
        self.assertIsNone(estado(self.c)["dias"]["agua"])
        self.op(kind="add", tipo="agua", qtd=1000); self.op(kind="consumo", tipo="agua", qtd=100, data="2026-12-01"); self.op(kind="consumo", tipo="agua", qtd=50, data="2026-12-02")
        s = estado(self.c); self.assertEqual(s["media"]["agua"], 75); self.assertAlmostEqual(s["dias"]["agua"], 850 / 75)
        self.assertRaises(Err, self.op, kind="consumo", tipo="agua", qtd=5000)
    def test_descarte_fora_da_media(self):
        self.op(kind="add", tipo="alimento", qtd=5000); self.op(kind="consumo", tipo="alimento", qtd=500); self.op(kind="descarte", qtd=1000)
        s = estado(self.c); self.assertEqual(s["alimento"], 3500); self.assertEqual(s["media"]["alimento"], 500)
    def test_energia_limites(self):
        self.assertEqual(energia(100, 200, 500, 0), {"final": 200, "excedente": 400, "nao_atendida": 0})
        self.assertEqual(energia(100, 200, 0, 300), {"final": 0, "excedente": 0, "nao_atendida": 200})
        self.op(kind="bat_cap", qtd=2, unidade="kWh"); self.assertRaises(Err, self.op, kind="bat_carga", qtd=3000)
    def test_eletro_wh_e_solar_seed(self):
        self.op(kind="bat_cap", qtd=2000); self.op(kind="bat_carga", qtd=1000); self.op(kind="eletro", nome="TV", watts=100); self.op(kind="uso", id=1, horas=3)
        self.assertEqual(estado(self.c)["bat"]["atual"], 700); self.assertRaises(Err, self.op, kind="eletro", nome="tv", watts=5)
        self.op(kind="solar", seed=1, data="2026-12-01"); a = estado(self.c)["media"]["geracao"]; self.op(kind="desfazer") if False else None
        c2 = conn(tempfile.mktemp()); operar(c2, dict(kind="solar", seed=1, data="2026-12-01")); self.assertEqual(estado(c2)["media"]["geracao"], a)
    def test_desfazer_e_persistencia(self):
        self.op(kind="add", tipo="agua", qtd=100); self.op(kind="consumo", tipo="agua", qtd=40)
        h = estado(self.c)["historico"][0]["id"]; desfazer(self.c, h); s = estado(self.c)
        self.assertEqual(s["agua"], 100); self.assertIsNone(s["media"]["agua"]); self.assertEqual(s["historico"][0]["operacao"], "Operação desfeita")
        self.assertRaises(Err, desfazer, self.c, h); self.assertEqual(estado(conn(self.p))["agua"], 100)
    def test_alerta_critico(self):
        self.op(kind="add", tipo="agua", qtd=100); self.op(kind="consumo", tipo="agua", qtd=50)
        a = estado(self.c)["alertas"]; self.assertEqual((a[0]["categoria"], a[0]["gravidade"]), ("Água", "crítico"))
if __name__ == "__main__": unittest.main()
