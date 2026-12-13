import json, random, datetime as dt
class Err(Exception): pass
U = {"agua": "L", "alimento": "g"}
def hoje(): return dt.date.today().isoformat()
def agora(): return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def num(d, k, inteiro=False):
    try: v = float(d.get(k))
    except (TypeError, ValueError): raise Err(f"Valor inválido em '{k}'.")
    if v != v or v in (float("inf"), float("-inf")): raise Err(f"Valor inválido em '{k}'.")
    if v < 0: raise Err(f"'{k}' não pode ser negativo.")
    if inteiro and v != int(v): raise Err(f"'{k}' deve ser um número inteiro.")
    return v
def log(c, cat, op, qtd, un, desc, rev=None):
    c.execute("INSERT INTO historico(ts,categoria,operacao,qtd,unidade,descricao,rev) VALUES(?,?,?,?,?,?,?)",
              (agora(), cat, op, qtd, un, desc, json.dumps(rev) if rev else None))
def bat(c): r = c.execute("SELECT capacidade_wh,atual_wh FROM bateria").fetchone(); return r[0], r[1]
def estoque(c, t): return c.execute("SELECT qtd FROM estoques WHERE tipo=?", (t,)).fetchone()[0]
def energia(atual, cap, ger, cons):
    """Regra do enunciado: final=min(cap,max(0,atual+ger-cons)); separa excedente e demanda não atendida."""
    bruto = atual + ger - cons
    final = min(cap, max(0, bruto))
    return {"final": final, "excedente": max(0, bruto - cap), "nao_atendida": max(0, -bruto)}
def media(valores):
    return sum(valores) / len(valores) if valores else None
def dias_restantes(estq, med):
    return None if not med else estq / med
def medias_consumo(c, tipo):
    r = [x[0] for x in c.execute("SELECT SUM(qtd) FROM consumos WHERE tipo=? GROUP BY data", (tipo,))]
    return media(r)
def nivel_solar(rng):
    n = rng.choices(["alta", "moderada", "baixa", "ausente"], [2, 4, 3, 1])[0]
    lim = {"alta": (700, 1000), "moderada": (350, 700), "baixa": (50, 350), "ausente": (0, 0)}[n]
    return n, round(rng.uniform(*lim), 1)
def operar(c, d):
    k = d.get("kind"); hoje_ = d.get("data") or hoje()
    try: dt.date.fromisoformat(hoje_)
    except ValueError: raise Err("Data inválida.")
    with c:
        if k == "pessoas":
            q = int(num(d, "qtd", True)); prev = c.execute("SELECT qtd FROM habitantes").fetchone()[0]
            c.execute("UPDATE habitantes SET qtd=?", (q,))
            log(c, "Habitantes", "Alteração de habitantes", q, "pessoas", f"De {prev} para {q}", {"pessoas": prev})
        elif k in ("add", "consumo", "descarte"):
            t = "alimento" if k == "descarte" else d.get("tipo")
            if t not in U or (k == "descarte" and t != "alimento"): raise Err("Tipo de recurso inválido.")
            q = num(d, "qtd"); prev = estoque(c, t)
            if q == 0: raise Err("Informe uma quantidade maior que zero.")
            if k != "add" and q > prev: raise Err(f"Estoque insuficiente: há {prev:g} {U[t]}.")
            c.execute("UPDATE estoques SET qtd=? WHERE tipo=?", (prev + q if k == "add" else prev - q, t))
            rev = {"estoque": [t, prev]}
            if k == "consumo":
                rev["consumo"] = c.execute("INSERT INTO consumos(tipo,data,qtd) VALUES(?,?,?)", (t, hoje_, q)).lastrowid
            if k == "descarte": rev["descarte"] = c.execute("INSERT INTO descartes(data,qtd) VALUES(?,?)", (hoje_, q)).lastrowid
            log(c, "Água" if t == "agua" else "Alimentos", {"add": "Entrada", "consumo": "Registro de consumo", "descarte": "Descarte"}[k],
                q if k == "add" else -q, U[t], d.get("descricao") or "", rev)
        elif k == "bat_cap":
            q = num(d, "qtd") * (1000 if d.get("unidade") == "kWh" else 1); cap, atual = bat(c)
            c.execute("UPDATE bateria SET capacidade_wh=?, atual_wh=?", (q, min(atual, q)))
            log(c, "Bateria", "Capacidade definida", q, "Wh", "Carga ajustada ao limite" if atual > q else "", {"bat": [cap, atual]})
        elif k == "bat_carga":
            q = num(d, "qtd") * (1000 if d.get("unidade") == "kWh" else 1); cap, atual = bat(c)
            if q > cap: raise Err(f"Energia acima da capacidade máxima ({cap:g} Wh).")
            c.execute("UPDATE bateria SET atual_wh=?", (q,))
            log(c, "Bateria", "Carga informada", q, "Wh", "", {"bat": [cap, atual]})
        elif k == "eletro":
            nome = (d.get("nome") or "").strip(); w = num(d, "watts")
            if not nome: raise Err("Informe o nome do equipamento.")
            if c.execute("SELECT 1 FROM eletronicos WHERE lower(nome)=lower(?)", (nome,)).fetchone(): raise Err("Equipamento já cadastrado.")
            i = c.execute("INSERT INTO eletronicos(nome,watts) VALUES(?,?)", (nome, w)).lastrowid
            log(c, "Eletrônicos", "Cadastro", w, "W", nome, {"eletro": i})
        elif k == "uso":
            e = c.execute("SELECT * FROM eletronicos WHERE id=?", (d.get("id"),)).fetchone()
            if not e: raise Err("Equipamento inexistente.")
            h = num(d, "horas")
            if h > 24: raise Err("O tempo de uso diário não pode passar de 24 h.")
            wh = e["watts"] * h; cap, atual = bat(c); r = energia(atual, cap, 0, wh)
            c.execute("UPDATE bateria SET atual_wh=?", (r["final"],))
            uid = c.execute("INSERT INTO uso_eletronicos(eletronico_id,data,horas,wh) VALUES(?,?,?,?)", (e["id"], hoje_, h, wh)).lastrowid
            log(c, "Energia", "Consumo de " + e["nome"], -wh, "Wh", f"{h:g} h; demanda não atendida: {r['nao_atendida']:g} Wh", {"bat": [cap, atual], "uso": uid})
        elif k == "solar":
            if c.execute("SELECT 1 FROM geracao_solar WHERE data=?", (hoje_,)).fetchone(): raise Err("Já existe geração para esta data.")
            seed = int(d.get("seed") or 42); rng = random.Random(seed * 100003 + dt.date.fromisoformat(hoje_).toordinal())
            nivel, wh = nivel_solar(rng); cap, atual = bat(c); r = energia(atual, cap, wh, 0)
            c.execute("UPDATE bateria SET atual_wh=?", (r["final"],))
            gid = c.execute("INSERT INTO geracao_solar(data,wh,nivel) VALUES(?,?,?)", (hoje_, wh, nivel)).lastrowid
            log(c, "Energia", "Geração solar (simulada)", wh, "Wh", f"Nível {nivel}; excedente não armazenado: {r['excedente']:g} Wh", {"bat": [cap, atual], "solar": gid})
        elif k == "umidade":
            ult = c.execute("SELECT umidade FROM ambiental ORDER BY id DESC LIMIT 1").fetchone()
            rng = random.Random(int(d.get("seed") or 7) + c.execute("SELECT COUNT(*) FROM ambiental").fetchone()[0])
            u = round(min(100, max(0, (ult[0] if ult else 60) + rng.uniform(-18, 18))), 1)
            i = c.execute("INSERT INTO ambiental(ts,umidade) VALUES(?,?)", (agora(), u)).lastrowid
            log(c, "Ambiental", "Registro de umidade (simulado)", u, "%", "Estimativa local, sem precisão meteorológica", {"amb": i})
        else: raise Err("Operação desconhecida.")

def desfazer(c, hid):
    with c:
        ult = c.execute("SELECT * FROM historico WHERE rev IS NOT NULL AND desfeito=0 ORDER BY id DESC LIMIT 1").fetchone()
        if not ult or ult["id"] != hid: raise Err("Só é possível desfazer a operação mais recente ainda ativa.")
        r = json.loads(ult["rev"])
        if "estoque" in r: c.execute("UPDATE estoques SET qtd=? WHERE tipo=?", (r["estoque"][1], r["estoque"][0]))
        if "pessoas" in r: c.execute("UPDATE habitantes SET qtd=?", (r["pessoas"],))
        if "bat" in r: c.execute("UPDATE bateria SET capacidade_wh=?, atual_wh=?", tuple(r["bat"]))
        for chave, tab in (("consumo", "consumos"), ("descarte", "descartes"), ("uso", "uso_eletronicos"), ("solar", "geracao_solar"), ("amb", "ambiental")):
            if chave in r: c.execute(f"DELETE FROM {tab} WHERE id=?", (r[chave],))
        if "eletro" in r:
            c.execute("DELETE FROM uso_eletronicos WHERE eletronico_id=?", (r["eletro"],)); c.execute("DELETE FROM eletronicos WHERE id=?", (r["eletro"],))
        c.execute("UPDATE historico SET desfeito=1 WHERE id=?", (hid,))
        log(c, ult["categoria"], "Operação desfeita", None, ult["unidade"], f"Reversão do registro #{hid}")

def estado(c):
    h = c.execute("SELECT qtd FROM habitantes").fetchone()[0]
    cap, atual = bat(c); ag, al = estoque(c, "agua"), estoque(c, "alimento")
    ma, mf = medias_consumo(c, "agua"), medias_consumo(c, "alimento")
    gm = media([x[0] for x in c.execute("SELECT wh FROM geracao_solar")])
    cm = media([x[0] for x in c.execute("SELECT SUM(wh) FROM uso_eletronicos GROUP BY data")])
    pct = (atual / cap * 100) if cap else 0
    if gm is None or cm is None: aut = {"texto": "Dados insuficientes", "dias": None, "saldo": None}
    else:
        s = gm - cm
        if s >= 0: aut = {"texto": "Superávit" if s > 0 else "Equilíbrio", "dias": None, "saldo": s}
        else: aut = {"texto": "Bateria esgota em %.1f dias" % (atual / -s) if atual > 0 else "Bateria zerada com déficit", "dias": atual / -s, "saldo": s}
    ds = [(dt.date.today() - dt.timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    def serie(sql, args=()):
        m = dict(c.execute(sql, args).fetchall()); return [m.get(x) for x in ds]
    sa = serie("SELECT data,SUM(qtd) FROM consumos WHERE tipo='agua' GROUP BY data"); sf = serie("SELECT data,SUM(qtd) FROM consumos WHERE tipo='alimento' GROUP BY data")
    se = serie("SELECT data,SUM(wh) FROM uso_eletronicos GROUP BY data"); sg = serie("SELECT data,wh FROM geracao_solar")
    est = lambda s, m: [(v if v is not None else m) for v in s]
    alertas = []
    def sev(n, dias, rec, cat):
        if dias is None: return
        g = "crítico" if dias < 3 else "preocupante" if dias < 7 else "atenção" if dias < 14 else None
        if g: alertas.append({"categoria": n, "gravidade": g, "motivo": f"Restam {dias:.1f} dias de {rec}.", "acao": f"Reveja o consumo diário de {rec}.", "ordem": cat})
    sev("Água", dias_restantes(ag, ma), "água", 1); sev("Alimentos", dias_restantes(al, mf), "comida", 2)
    if cap and atual == 0 and aut["saldo"] is not None and aut["saldo"] < 0:
        alertas.append({"categoria": "Energia", "gravidade": "crítico", "motivo": "Bateria zerada com déficit energético.", "acao": "Reduza o uso de equipamentos.", "ordem": 3})
    elif aut["dias"] is not None: sev("Energia", aut["dias"], "bateria", 3)
    um = [x[0] for x in c.execute("SELECT umidade FROM ambiental ORDER BY id DESC LIMIT 2")]
    if len(um) == 2 and abs(um[0] - um[1]) >= 15:
        alertas.append({"categoria": "Ambiental", "gravidade": "atenção", "motivo": f"Umidade variou {um[0]-um[1]:+.1f} p.p. (estimativa local).", "acao": "Observe as condições do ambiente.", "ordem": 4})
    alertas.sort(key=lambda a: a["ordem"])
    rows = lambda sql: [dict(r) for r in c.execute(sql)]
    return {"hoje": hoje(), "habitantes": h, "agua": ag, "alimento": al, "bat": {"cap": cap, "atual": atual, "pct": pct},
            "media": {"agua": ma, "alimento": mf, "geracao": gm, "energia": cm},
            "dias": {"agua": dias_restantes(ag, ma), "alimento": dias_restantes(al, mf)}, "autonomia": aut,
            "series": {"datas": ds, "agua": sa, "alimento": sf, "energia": se, "geracao": sg, "agua_est": est(sa, ma), "alimento_est": est(sf, mf),
                       "umidade": [x[0] for x in c.execute("SELECT umidade FROM ambiental ORDER BY id DESC LIMIT 14")][::-1]},
            "alertas": alertas, "eletronicos": rows("SELECT * FROM eletronicos"),
            "historico": rows("SELECT id,ts,categoria,operacao,qtd,unidade,descricao,desfeito,rev IS NOT NULL AS desfazivel FROM historico ORDER BY id DESC LIMIT 200")}
