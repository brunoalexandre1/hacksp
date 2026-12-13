import sys, os, tempfile, unittest, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from database import conn
from core import operar, desfazer, estado, Err
class T(unittest.TestCase):
    def setUp(self): self.p = tempfile.mktemp(suffix=".sqlite"); self.c = conn(self.p)
    def op(self, **k): operar(self.c, k)
    def test_capacidade_e_media(self):
        self.assertRaises(Err, self.op, kind="add", tipo="agua", qtd=10)
        self.op(kind="cap", tipo="agua", qtd=1000); self.op(kind="add", tipo="agua", qtd=900); self.assertRaises(Err, self.op, kind="add", tipo="agua", qtd=200)
        self.op(kind="setor", nome="UTI"); self.op(kind="consumo", tipo="agua", qtd=100, setor_id=1, data="2026-12-01"); self.op(kind="consumo", tipo="agua", qtd=50, data="2026-12-02")
        e = estado(self.c); self.assertEqual(e["est"]["agua"]["media"], 75); self.assertAlmostEqual(e["est"]["agua"]["dias"], 750 / 75)
        self.assertRaises(Err, self.op, kind="consumo", tipo="agua", qtd=9999); self.assertRaises(Err, self.op, kind="cap", tipo="agua", qtd=100)
    def test_oxigenio_e_descarte(self):
        self.op(kind="cap", tipo="oxigenio", qtd=500); self.op(kind="add", tipo="oxigenio", qtd=400); self.op(kind="consumo", tipo="oxigenio", qtd=100)
        self.assertEqual(estado(self.c)["est"]["oxigenio"]["dias"], 3)
        self.op(kind="cap", tipo="alimento", qtd=9000); self.op(kind="add", tipo="alimento", qtd=5000); self.op(kind="consumo", tipo="alimento", qtd=500); self.op(kind="descarte", qtd=1000)
        e = estado(self.c)["est"]["alimento"]; self.assertEqual((e["qtd"], e["media"]), (3500, 500))
    def test_medicamentos_e_validade(self):
        v = (dt.date.today() + dt.timedelta(days=5)).isoformat(); self.op(kind="med", nome="Dipirona", qtd=10, validade=v)
        self.assertRaises(Err, self.op, kind="med", nome="Dipirona", qtd=1, validade=v); self.assertRaises(Err, self.op, kind="med", nome="X", qtd=1.5, validade=v)
        self.assertRaises(Err, self.op, kind="med", nome="Y", qtd=1, validade="31/02/2026"); self.op(kind="med_mov", id=1, qtd=4, mov="uso"); self.assertRaises(Err, self.op, kind="med_mov", id=1, qtd=9, mov="uso")
        e = estado(self.c); self.assertEqual(e["meds"][0]["qtd"], 6); self.assertEqual(e["alertas"][0]["gravidade"], "preocupante")
    def test_manutencao(self):
        self.op(kind="equip", nome="Ventilador", intervalo_dias=30, ultima=(dt.date.today() - dt.timedelta(days=40)).isoformat())
        self.assertEqual(estado(self.c)["alertas"][0]["gravidade"], "preocupante"); self.op(kind="equip_manut", id=1)
        self.assertEqual(estado(self.c)["equip"][0]["dias_ate"], 30); self.assertRaises(Err, self.op, kind="equip", nome="Z", intervalo_dias=0)
    def test_equipe_pacientes_desfazer(self):
        self.op(kind="setor", nome="UTI"); self.op(kind="equipe", nome="Ana", funcao="Enfermeira", setor_id=1); self.op(kind="equipe_disp", id=1)
        self.assertEqual(estado(self.c)["alertas"][0]["gravidade"], "crítico"); desfazer(self.c, estado(self.c)["historico"][0]["id"]); self.assertEqual(estado(self.c)["equipe"][0]["disponivel"], 1)
        self.op(kind="paciente", nome="João", setor_id=1, estado="Atenção", necessidade="O2"); self.assertRaises(Err, self.op, kind="paciente", nome="M", setor_id=9, estado="Atenção")
        self.op(kind="paciente_upd", id=1, estado="Crítico"); self.assertEqual(estado(conn(self.p))["pacientes"][0]["estado"], "Crítico")
    def test_desfazer_consumo(self):
        self.op(kind="cap", tipo="agua", qtd=100); self.op(kind="add", tipo="agua", qtd=100); self.op(kind="consumo", tipo="agua", qtd=40)
        h = estado(self.c)["historico"][0]["id"]; desfazer(self.c, h); e = estado(self.c); self.assertEqual(e["est"]["agua"]["qtd"], 100); self.assertIsNone(e["est"]["agua"]["media"]); self.assertRaises(Err, desfazer, self.c, h)
if __name__ == "__main__": unittest.main()
