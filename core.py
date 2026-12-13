import json, datetime as dt
class Err(Exception): pass
U = {"agua": "L", "alimento": "g", "oxigenio": "L", "energia": "Wh"}; N = {"agua": "Água", "alimento": "Alimentos", "oxigenio": "Oxigênio", "energia": "Energia"}
ESTADOS = ("Estável", "Atenção", "Crítico")
def fm(v): return f"{v:.10g}"  # evita notação científica (1e+06) em valores grandes, como Wh
def hoje(): return dt.date.today().isoformat()
def agora(): return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def num(d, k, inteiro=False):
    try: v = float(d.get(k))
    except (TypeError, ValueError): raise Err(f"Valor inválido em '{k}'.")
    if v != v or abs(v) == float("inf"): raise Err(f"Valor inválido em '{k}'.")
    if v < 0: raise Err(f"'{k}' não pode ser negativo.")
    if inteiro and v != int(v): raise Err(f"'{k}' deve ser um número inteiro.")
    return int(v) if inteiro else v
def data(d, k="data", padrao=True, fut=365):
    v = d.get(k) or (hoje() if padrao else "")
    try: x = dt.date.fromisoformat(v)
    except (ValueError, TypeError): raise Err("Data inválida.")
    if x < dt.date(2000, 1, 1) or x > dt.date.today() + dt.timedelta(days=fut):
        raise Err("Esta data não pode ser futura." if fut == 0 else "Data fora do intervalo permitido.")
    return x.isoformat()
def txt(d, k, rot):
    v = (d.get(k) or "").strip()
    if not v: raise Err(f"Informe {rot}.")
    return v
def log(c, cat, op, qtd, un, desc, rev=None):
    c.execute("INSERT INTO historico(ts,categoria,operacao,qtd,unidade,descricao,rev) VALUES(?,?,?,?,?,?,?)", (agora(), cat, op, qtd, un, desc, json.dumps(rev) if rev else None))
def setor(c, d, obrig=False):
    v = d.get("setor_id")
    if v in (None, ""):
        if obrig: raise Err("Escolha um setor.")
        return None
    if not c.execute("SELECT 1 FROM setores WHERE id=?", (v,)).fetchone(): raise Err("Setor inexistente.")
    return int(v)
def linha(c, tab, i, msg):
    r = c.execute(f"SELECT * FROM {tab} WHERE id=?", (i,)).fetchone()
    if not r: raise Err(msg)
    return r
def inserir(c, tab, **cols):
    try: return c.execute(f"INSERT INTO {tab}({','.join(cols)}) VALUES({','.join('?'*len(cols))})", tuple(cols.values())).lastrowid
    except Exception as e:
        if "UNIQUE" in str(e): raise Err("Já existe um registro com esse nome.")
        raise
def operar(c, d):
    k = d.get("kind")
    with c:
        if k == "setor":
            n = txt(d, "nome", "o nome do setor"); i = inserir(c, "setores", nome=n); log(c, "Setores", "Cadastro de setor", None, None, n, [["del", "setores", i]])
        elif k in ("add", "consumo", "descarte"):
            t = "alimento" if k == "descarte" else d.get("tipo")
            if t not in U: raise Err("Recurso inválido.")
            q = num(d, "qtd")
            if q == 0: raise Err("Informe uma quantidade maior que zero.")
            qtd, cap = c.execute("SELECT qtd,capacidade FROM estoques WHERE tipo=?", (t,)).fetchone()
            if k == "add":
                if cap == 0: raise Err("Defina a capacidade total deste recurso antes de adicionar.")
                if qtd + q > cap + 1e-9: raise Err(f"Passa da capacidade total ({fm(cap)} {U[t]}). Cabem mais {fm(cap-qtd)} {U[t]}.")
            elif q > qtd + 1e-9: raise Err(f"Estoque insuficiente: há {fm(qtd)} {U[t]}.")
            c.execute("UPDATE estoques SET qtd=? WHERE tipo=?", (min(cap, round(qtd + q, 6)) if k == "add" else max(0, round(qtd - q, 6)), t)); rev = [["set", "estoques", "tipo", t, {"qtd": qtd}]]
            sid = None
            if k == "consumo": sid = setor(c, d); rev.append(["del", "consumos", inserir(c, "consumos", tipo=t, setor_id=sid, data=data(d), qtd=q)])
            if k == "descarte": rev.append(["del", "descartes", inserir(c, "descartes", data=data(d, "data", True, 0), qtd=q)])
            log(c, N[t], {"add": "Entrada", "consumo": "Consumo", "descarte": "Descarte"}[k] + (" agendado" if k == "consumo" and data(d) > hoje() else ""), q if k == "add" else -q, U[t], d.get("descricao") or "", rev)
        elif k == "cap":
            t = d.get("tipo"); q = num(d, "qtd")
            if t not in U: raise Err("Recurso inválido.")
            qtd, cap = c.execute("SELECT qtd,capacidade FROM estoques WHERE tipo=?", (t,)).fetchone()
            if q < qtd: raise Err(f"A capacidade não pode ser menor que o estoque atual ({fm(qtd)} {U[t]}).")
            c.execute("UPDATE estoques SET capacidade=? WHERE tipo=?", (q, t)); log(c, N[t], "Capacidade definida", q, U[t], "", [["set", "estoques", "tipo", t, {"capacidade": cap}]])
        elif k == "med":
            n = txt(d, "nome", "o nome do medicamento"); q = num(d, "qtd", True); v = data(d, "validade", False, 36500)
            i = inserir(c, "medicamentos", nome=n, qtd=q, validade=v); log(c, "Medicamentos", "Cadastro", q, "un", f"{n}, validade {v}", [["del", "medicamentos", i]])
        elif k == "med_mov":
            m = linha(c, "medicamentos", d.get("id"), "Medicamento inexistente."); q = num(d, "qtd", True); sinal = 1 if d.get("mov") == "add" else -1 if d.get("mov") == "uso" else 0
            if not sinal: raise Err("Movimento inválido.")
            if q == 0: raise Err("Informe uma quantidade maior que zero.")
            if sinal < 0 and q > m["qtd"]: raise Err(f"Estoque insuficiente: há {m['qtd']} un.")
            c.execute("UPDATE medicamentos SET qtd=? WHERE id=?", (m["qtd"] + sinal * q, m["id"])); log(c, "Medicamentos", "Entrada" if sinal > 0 else "Uso", sinal * q, "un", m["nome"], [["set", "medicamentos", "id", m["id"], {"qtd": m["qtd"]}]])
        elif k == "equip":
            n = txt(d, "nome", "o nome do equipamento"); iv = num(d, "intervalo_dias", True)
            if iv < 1: raise Err("O período entre manutenções deve ser de pelo menos 1 dia.")
            i = inserir(c, "equipamentos", nome=n, setor_id=setor(c, d), ultima_manutencao=data(d, "ultima", True, 0), intervalo_dias=iv); log(c, "Equipamentos", "Cadastro", iv, "dias", n, [["del", "equipamentos", i]])
        elif k == "equip_manut":
            e = linha(c, "equipamentos", d.get("id"), "Equipamento inexistente."); v = data(d, "data", True, 0)
            c.execute("UPDATE equipamentos SET ultima_manutencao=? WHERE id=?", (v, e["id"])); log(c, "Equipamentos", "Manutenção realizada", None, None, f"{e['nome']} em {v}", [["set", "equipamentos", "id", e["id"], {"ultima_manutencao": e["ultima_manutencao"]}]])
        elif k == "equipe":
            n = txt(d, "nome", "o nome do funcionário"); i = inserir(c, "equipe", nome=n, funcao=txt(d, "funcao", "a função"), setor_id=setor(c, d), disponivel=1); log(c, "Equipe", "Cadastro", None, None, n, [["del", "equipe", i]])
        elif k == "equipe_disp":
            e = linha(c, "equipe", d.get("id"), "Funcionário inexistente."); v = 1 - e["disponivel"]
            c.execute("UPDATE equipe SET disponivel=? WHERE id=?", (v, e["id"])); log(c, "Equipe", "Disponível" if v else "Indisponível", None, None, e["nome"], [["set", "equipe", "id", e["id"], {"disponivel": e["disponivel"]}]])
        elif k == "paciente":
            n = txt(d, "nome", "o nome do paciente")
            if d.get("estado") not in ESTADOS: raise Err("Estado inválido.")
            i = inserir(c, "pacientes", nome=n, setor_id=setor(c, d, True), estado=d["estado"], necessidade=(d.get("necessidade") or "").strip()); log(c, "Pacientes", "Cadastro", None, None, f"{n} ({d['estado']})", [["del", "pacientes", i]])
        elif k == "paciente_upd":
            p = linha(c, "pacientes", d.get("id"), "Paciente inexistente.")
            if d.get("estado") not in ESTADOS: raise Err("Estado inválido.")
            nec = (d.get("necessidade") if d.get("necessidade") is not None else p["necessidade"]).strip()
            c.execute("UPDATE pacientes SET estado=?, necessidade=? WHERE id=?", (d["estado"], nec, p["id"])); log(c, "Pacientes", "Atualização", None, None, f"{p['nome']}: {p['estado']} → {d['estado']}", [["set", "pacientes", "id", p["id"], {"estado": p["estado"], "necessidade": p["necessidade"]}]])
        elif k in ("equipe_del", "paciente_del"):
            tab = "equipe" if k == "equipe_del" else "pacientes"; r = linha(c, tab, d.get("id"), "Registro inexistente."); row = dict(r)
            c.execute(f"DELETE FROM {tab} WHERE id=?", (r["id"],)); log(c, "Equipe" if tab == "equipe" else "Pacientes", "Remoção", None, None, r["nome"], [["ins", tab, row]])
        elif k == "cancelar_agendado":
            r = linha(c, "consumos", d.get("id"), "Consumo inexistente.")
            if r["data"] <= hoje(): raise Err("Só é possível cancelar consumos agendados para datas futuras.")
            qtd, cap = c.execute("SELECT qtd,capacidade FROM estoques WHERE tipo=?", (r["tipo"],)).fetchone()
            c.execute("UPDATE estoques SET qtd=? WHERE tipo=?", (min(cap, round(qtd + r["qtd"], 6)), r["tipo"])); c.execute("DELETE FROM consumos WHERE id=?", (r["id"],))
            log(c, N[r["tipo"]], "Consumo agendado cancelado", r["qtd"], U[r["tipo"]], f"Previsto para {r['data']}", [["set", "estoques", "tipo", r["tipo"], {"qtd": qtd}], ["ins", "consumos", dict(r)]])
        else: raise Err("Operação desconhecida.")
def desfazer(c, hid):
    with c:
        u = c.execute("SELECT * FROM historico WHERE rev IS NOT NULL AND desfeito=0 ORDER BY id DESC LIMIT 1").fetchone()
        if not u or u["id"] != hid: raise Err("Só é possível desfazer a operação mais recente ainda ativa.")
        for p in reversed(json.loads(u["rev"])):
            if p[0] == "del": c.execute(f"DELETE FROM {p[1]} WHERE id=?", (p[2],))
            elif p[0] == "ins": c.execute(f"INSERT INTO {p[1]}({','.join(p[2])}) VALUES({','.join('?'*len(p[2]))})", tuple(p[2].values()))
            else: c.execute(f"UPDATE {p[1]} SET {','.join(k+'=?' for k in p[4])} WHERE {p[2]}=?", (*p[4].values(), p[3]))
        c.execute("UPDATE historico SET desfeito=1 WHERE id=?", (hid,)); log(c, u["categoria"], "Operação desfeita", None, u["unidade"], f"Reversão do registro #{hid}")
def media(v): return sum(v) / len(v) if v else None
def estado(c):
    h = dt.date.today(); rows = lambda q: [dict(r) for r in c.execute(q)]
    est = {}; al = []
    def sev(g, dias, txt_, cat):
        if dias is not None and (g := "crítico" if dias < 3 else "preocupante" if dias < 7 else "atenção" if dias < 14 else None): al.append({"categoria": cat, "gravidade": g, "motivo": f"Restam {dias:.1f} dias de {txt_}.", "acao": f"Reveja o consumo de {txt_} e peça reposição."})
    ds = [(h - dt.timedelta(days=i)).isoformat() for i in range(6, -1, -1)]; series = {"datas": ds}
    for t in U:
        qtd, cap = c.execute("SELECT qtd,capacidade FROM estoques WHERE tipo=?", (t,)).fetchone()
        por_dia = dict(c.execute("SELECT data,SUM(qtd) FROM consumos WHERE tipo=? AND data<=? GROUP BY data", (t, hoje())).fetchall()); m = media(list(por_dia.values()))
        dias = qtd / m if m else None
        est[t] = {"qtd": qtd, "cap": cap, "pct": qtd / cap * 100 if cap else 0, "media": m, "dias": dias}
        series[t] = [por_dia.get(x) for x in ds]; series[t + "_est"] = [por_dia.get(x, m) for x in ds]
        sev(None, dias, N[t].lower() if t != "alimento" else "comida", N[t])
    setores = rows("SELECT id,nome FROM setores")
    for s in setores: s["consumo"] = {t: c.execute("SELECT COALESCE(SUM(qtd),0) FROM consumos WHERE tipo=? AND setor_id=? AND data>=? AND data<=?", (t, s["id"], ds[0], hoje())).fetchone()[0] for t in U}
    semsetor = {"id": None, "nome": "Sem setor", "consumo": {t: c.execute("SELECT COALESCE(SUM(qtd),0) FROM consumos WHERE tipo=? AND setor_id IS NULL AND data>=? AND data<=?", (t, ds[0], hoje())).fetchone()[0] for t in U}}
    if any(semsetor["consumo"].values()): setores.append(semsetor)
    meds = rows("SELECT * FROM medicamentos ORDER BY validade")
    for m in meds:
        m["dias_validade"] = (dt.date.fromisoformat(m["validade"]) - h).days; dv = m["dias_validade"]
        g = "crítico" if dv < 0 else "preocupante" if dv <= 7 else "atenção" if dv <= 30 else None
        if g: al.append({"categoria": "Medicamentos", "gravidade": g, "motivo": f"{m['nome']}: " + (f"vencido há {-dv} dias." if dv < 0 else f"vence em {dv} dias."), "acao": "Separe o lote e use primeiro os que vencem antes."})
    eq = rows("SELECT e.*, s.nome AS setor FROM equipamentos e LEFT JOIN setores s ON s.id=e.setor_id ORDER BY nome")
    for e in eq:
        prox = dt.date.fromisoformat(e["ultima_manutencao"]) + dt.timedelta(days=e["intervalo_dias"]); e["proxima"] = prox.isoformat(); dd = (prox - h).days; e["dias_ate"] = dd
        g = "preocupante" if dd < 0 else "atenção" if dd <= 7 else None
        if g: al.append({"categoria": "Equipamentos", "gravidade": g, "motivo": f"{e['nome']}: manutenção " + (f"atrasada há {-dd} dias." if dd < 0 else f"em {dd} dias."), "acao": "Agende a manutenção."})
    eqp = rows("SELECT q.*, s.nome AS setor FROM equipe q LEFT JOIN setores s ON s.id=q.setor_id ORDER BY q.nome")
    if eqp and not any(x["disponivel"] for x in eqp): al.append({"categoria": "Equipe", "gravidade": "crítico", "motivo": "Nenhum funcionário disponível.", "acao": "Convoque a equipe de sobreaviso."})
    pac = rows("SELECT p.*, s.nome AS setor FROM pacientes p JOIN setores s ON s.id=p.setor_id ORDER BY CASE estado WHEN 'Crítico' THEN 0 WHEN 'Atenção' THEN 1 ELSE 2 END, p.nome")
    ordem = {"Água": 1, "Alimentos": 2, "Oxigênio": 3, "Energia": 4, "Medicamentos": 5, "Equipamentos": 6, "Equipe": 7}; al.sort(key=lambda a: ordem[a["categoria"]])
    return {"hoje": hoje(), "est": est, "series": series, "setores": setores, "meds": meds, "equip": eq, "equipe": eqp, "pacientes": pac, "alertas": al, "agendados": rows(f"SELECT c.id,c.tipo,c.data,c.qtd,s.nome AS setor FROM consumos c LEFT JOIN setores s ON s.id=c.setor_id WHERE c.data>'{hoje()}' ORDER BY c.data"),
            "historico": rows("SELECT id,ts,categoria,operacao,qtd,unidade,descricao,desfeito,rev IS NOT NULL AS desfazivel FROM historico ORDER BY id DESC LIMIT 200")}
