import sqlite3, os
DB = os.path.join(os.path.dirname(__file__), "data", "database.sqlite")
SCHEMA = """
CREATE TABLE IF NOT EXISTS habitantes(id INTEGER PRIMARY KEY CHECK(id=1), qtd INTEGER NOT NULL CHECK(qtd>=0));
CREATE TABLE IF NOT EXISTS estoques(tipo TEXT PRIMARY KEY CHECK(tipo IN('agua','alimento')), qtd REAL NOT NULL CHECK(qtd>=0));
CREATE TABLE IF NOT EXISTS bateria(id INTEGER PRIMARY KEY CHECK(id=1), capacidade_wh REAL NOT NULL CHECK(capacidade_wh>=0), atual_wh REAL NOT NULL CHECK(atual_wh>=0 AND atual_wh<=capacidade_wh));
CREATE TABLE IF NOT EXISTS eletronicos(id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL UNIQUE, watts REAL NOT NULL CHECK(watts>=0));
CREATE TABLE IF NOT EXISTS consumos(id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT NOT NULL CHECK(tipo IN('agua','alimento')), data TEXT NOT NULL, qtd REAL NOT NULL CHECK(qtd>=0));
CREATE TABLE IF NOT EXISTS descartes(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL, qtd REAL NOT NULL CHECK(qtd>=0));
CREATE TABLE IF NOT EXISTS uso_eletronicos(id INTEGER PRIMARY KEY AUTOINCREMENT, eletronico_id INTEGER NOT NULL REFERENCES eletronicos(id), data TEXT NOT NULL, horas REAL NOT NULL CHECK(horas>=0), wh REAL NOT NULL CHECK(wh>=0));
CREATE TABLE IF NOT EXISTS geracao_solar(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL UNIQUE, wh REAL NOT NULL CHECK(wh>=0), nivel TEXT NOT NULL, simulado INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS ambiental(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, umidade REAL NOT NULL CHECK(umidade BETWEEN 0 AND 100), simulado INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS historico(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, categoria TEXT NOT NULL, operacao TEXT NOT NULL, qtd REAL, unidade TEXT, descricao TEXT, rev TEXT, desfeito INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_cons ON consumos(tipo,data);
CREATE INDEX IF NOT EXISTS ix_hist ON historico(categoria,ts);
"""
def conn(path=DB):
    c = sqlite3.connect(path); c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON"); c.executescript(SCHEMA)
    c.execute("INSERT OR IGNORE INTO habitantes VALUES(1,0)")
    c.execute("INSERT OR IGNORE INTO estoques VALUES('agua',0),('alimento',0)")
    c.execute("INSERT OR IGNORE INTO bateria VALUES(1,0,0)")
    c.commit(); return c
