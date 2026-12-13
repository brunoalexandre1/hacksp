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
class T2(T):
    def test_futuro(self):
        self.op(kind="cap", tipo="agua", qtd=500); self.op(kind="add", tipo="agua", qtd=300)
        am = (dt.date.today() + dt.timedelta(days=1)).isoformat(); self.op(kind="consumo", tipo="agua", qtd=10, data=am)
        e = estado(self.c); self.assertEqual(e["est"]["agua"]["qtd"], 290); self.assertIsNone(e["est"]["agua"]["media"]); self.assertEqual(len(e["agendados"]), 1)
        self.assertRaises(Err, self.op, kind="consumo", tipo="agua", qtd=1, data="2099-01-01"); self.assertRaises(Err, self.op, kind="descarte", qtd=1, data=am)
        self.op(kind="cancelar_agendado", id=1); self.assertEqual(estado(self.c)["est"]["agua"]["qtd"], 300); self.assertRaises(Err, self.op, kind="cancelar_agendado", id=1)
        self.op(kind="consumo", tipo="agua", qtd=10, data=am); desfazer(self.c, estado(self.c)["historico"][0]["id"]); self.assertEqual(estado(self.c)["est"]["agua"]["qtd"], 300)
    def test_remocao_e_desfazer(self):
        self.op(kind="setor", nome="UTI"); self.op(kind="equipe", nome="Ana", funcao="Médica"); self.op(kind="paciente", nome="Rui", setor_id=1, estado="Crítico")
        self.op(kind="equipe_del", id=1); self.op(kind="paciente_del", id=1); e = estado(self.c); self.assertEqual((e["equipe"], e["pacientes"]), ([], []))
        desfazer(self.c, e["historico"][0]["id"]); self.assertEqual(estado(self.c)["pacientes"][0]["nome"], "Rui"); self.assertRaises(Err, self.op, kind="equipe_del", id=99)
    def test_decimais_e_datas(self):
        self.op(kind="cap", tipo="agua", qtd=0.3); self.op(kind="add", tipo="agua", qtd=0.1); self.op(kind="add", tipo="agua", qtd=0.2); self.assertEqual(estado(self.c)["est"]["agua"]["qtd"], 0.3)
        self.assertRaises(Err, self.op, kind="equip", nome="A", intervalo_dias=5, ultima="2099-01-01"); self.assertRaises(Err, self.op, kind="med_mov", id=1, qtd=1, mov="x")
    def test_energia(self):
        self.assertRaises(Err, self.op, kind="add", tipo="energia", qtd=10)
        self.op(kind="cap", tipo="energia", qtd=5000000); self.op(kind="add", tipo="energia", qtd=4000000)
        with self.assertRaises(Err) as m: self.op(kind="add", tipo="energia", qtd=2000000)
        self.assertIn("1000000 Wh", str(m.exception)); self.assertNotIn("e+", str(m.exception))
        self.op(kind="setor", nome="UTI"); self.op(kind="consumo", tipo="energia", qtd=500000, setor_id=1)
        e = estado(self.c); self.assertEqual(e["est"]["energia"]["qtd"], 3500000); self.assertEqual(e["est"]["energia"]["media"], 500000); self.assertEqual(e["est"]["energia"]["dias"], 7)
        self.assertEqual(e["alertas"][0]["categoria"], "Energia"); self.assertEqual(e["alertas"][0]["gravidade"], "atenção")
        self.assertEqual(e["setores"][0]["consumo"]["energia"], 500000); self.assertEqual(len(e["series"]["energia"]), 7)
        self.assertRaises(Err, self.op, kind="cap", tipo="energia", qtd=1000)
        desfazer(self.c, e["historico"][0]["id"]); self.assertEqual(estado(self.c)["est"]["energia"]["qtd"], 4000000)
    def test_migracao_banco_antigo(self):
        import sqlite3
        p = tempfile.mktemp(suffix=".sqlite"); o = sqlite3.connect(p)
        o.executescript("""CREATE TABLE setores(id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL UNIQUE);
CREATE TABLE estoques(tipo TEXT PRIMARY KEY CHECK(tipo IN('agua','alimento','oxigenio')), qtd REAL NOT NULL CHECK(qtd>=0), capacidade REAL NOT NULL DEFAULT 0 CHECK(capacidade>=0 AND qtd<=capacidade));
CREATE TABLE consumos(id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT NOT NULL CHECK(tipo IN('agua','alimento','oxigenio')), setor_id INTEGER REFERENCES setores(id), data TEXT NOT NULL, qtd REAL NOT NULL CHECK(qtd>=0));
CREATE INDEX ix_cons ON consumos(tipo,data);
INSERT INTO setores(nome) VALUES('UTI');
INSERT INTO estoques VALUES('agua',80,100),('alimento',0,0),('oxigenio',0,0);
INSERT INTO consumos(tipo,setor_id,data,qtd) VALUES('agua',1,'2026-12-01',20);""")
        o.commit(); o.close()
        c = conn(p); e = estado(c)
        self.assertEqual((e["est"]["agua"]["qtd"], e["est"]["agua"]["cap"], e["est"]["energia"]["qtd"]), (80, 100, 0)); self.assertEqual(e["est"]["agua"]["media"], 20)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM sqlite_master WHERE name LIKE '%_old'").fetchone()[0], 0); self.assertEqual(c.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='ix_cons'").fetchone()[0], 1)
        operar(c, dict(kind="cap", tipo="energia", qtd=1000)); operar(c, dict(kind="add", tipo="energia", qtd=500)); self.assertEqual(estado(c)["est"]["energia"]["qtd"], 500)
if __name__ == "__main__": unittest.main()
