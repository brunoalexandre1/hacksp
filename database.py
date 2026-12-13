import sqlite3, os
DB = os.path.join(os.path.dirname(__file__), "data", "database.sqlite")
SCHEMA = """
CREATE TABLE IF NOT EXISTS setores(id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS estoques(tipo TEXT PRIMARY KEY CHECK(tipo IN('agua','alimento','oxigenio')), qtd REAL NOT NULL CHECK(qtd>=0), capacidade REAL NOT NULL DEFAULT 0 CHECK(capacidade>=0 AND qtd<=capacidade));
CREATE TABLE IF NOT EXISTS consumos(id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT NOT NULL CHECK(tipo IN('agua','alimento','oxigenio')), setor_id INTEGER REFERENCES setores(id), data TEXT NOT NULL, qtd REAL NOT NULL CHECK(qtd>=0));
CREATE TABLE IF NOT EXISTS descartes(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL, qtd REAL NOT NULL CHECK(qtd>=0));
CREATE TABLE IF NOT EXISTS medicamentos(id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL UNIQUE, qtd INTEGER NOT NULL CHECK(qtd>=0), validade TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS equipamentos(id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL UNIQUE, setor_id INTEGER REFERENCES setores(id), ultima_manutencao TEXT NOT NULL, intervalo_dias INTEGER NOT NULL CHECK(intervalo_dias>0));
CREATE TABLE IF NOT EXISTS equipe(id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, funcao TEXT NOT NULL, setor_id INTEGER REFERENCES setores(id), disponivel INTEGER NOT NULL DEFAULT 1 CHECK(disponivel IN(0,1)));
CREATE TABLE IF NOT EXISTS pacientes(id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, setor_id INTEGER NOT NULL REFERENCES setores(id), estado TEXT NOT NULL CHECK(estado IN('Estável','Atenção','Crítico')), necessidade TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS historico(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, categoria TEXT NOT NULL, operacao TEXT NOT NULL, qtd REAL, unidade TEXT, descricao TEXT, rev TEXT, desfeito INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_cons ON consumos(tipo,data);CREATE INDEX IF NOT EXISTS ix_hist ON historico(categoria,ts);
"""
def conn(path=DB):
    c = sqlite3.connect(path); c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON"); c.executescript(SCHEMA)
    c.execute("INSERT OR IGNORE INTO estoques(tipo,qtd) VALUES('agua',0),('alimento',0),('oxigenio',0)")
    c.commit(); return c
