"""Gera dados 100% fictícios e reprodutíveis (seed fixa) para a demonstração.

Cria em data/: erp.csv, extrato.csv, ajustes.csv e planilha_financeira.xlsx
(o .xlsx pode ser enviado ao Google Drive e aberto no Google Planilhas).

Anomalias plantadas de propósito, para a conciliação ter o que achar:
8 valores divergentes, 6 ausentes no extrato, 5 ausentes no ERP (tarifas),
4 duplicados no ERP, 3 datas divergentes e 32 lançamentos sem nº de documento
no banco (que só casam pela regra de aproximação).
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEED, N = 42, 400
CLIENTES = ["Alfa Varejo S.A.", "Brisa Alimentos", "Cobalto Logística", "Delta Farma",
            "Eco Energia", "Fênix Têxtil", "Girassol Agro", "Horizonte Tech"]
FORNECEDORES = ["Papelaria Central", "Aço Brasil Ind.", "TransRápido Fretes", "CloudNet Serviços",
                "Limpe Bem Facilities", "Energia Sul", "Gráfica Impressão", "Contábil Associados"]
CENTROS = ["Comercial", "Operações", "TI", "Financeiro", "RH"]
DESC = {"Entrada": ["Recebimento NF", "Venda a prazo", "Contrato mensal"],
        "Saída": ["Pagamento NF", "Compra de insumos", "Serviço prestado", "Utilidades"]}


def gerar(destino: Path) -> None:
    rnd = random.Random(SEED)
    base = date(2026, 11, 1)
    erp, banco = [], []
    for i in range(1, N + 1):
        tipo = rnd.choices(["Entrada", "Saída"], weights=[4, 6])[0]
        parte = rnd.choice(CLIENTES if tipo == "Entrada" else FORNECEDORES)
        desc = rnd.choice(DESC[tipo])
        valor = round(rnd.uniform(80, 9000), 2)
        dia = base + timedelta(days=rnd.randint(0, 29))
        erp.append({"id_lancamento": f"L{i:05d}", "documento": f"DOC{100000 + i}", "data": dia,
                    "tipo": tipo, "parte": parte, "descricao": desc,
                    "centro_custo": rnd.choice(CENTROS), "valor": valor})
        banco.append({"id_extrato": f"B{i:05d}", "data": dia + timedelta(days=rnd.randint(0, 2)),
                      "documento": f"DOC{100000 + i}", "descricao": f"{desc} {parte}".upper()[:40],
                      "valor": valor if tipo == "Entrada" else -valor})

    pool = list(range(N))
    rnd.shuffle(pool)
    val_div, ausentes, data_div, dups = pool[:8], pool[8:14], pool[14:17], pool[17:21]
    sem_doc = pool[21:53]

    for i in val_div:                                   # valor diferente entre ERP e banco
        v = abs(banco[i]["valor"]) * (1 + rnd.choice([-1, 1]) * rnd.uniform(0.03, 0.12))
        banco[i]["valor"] = round(v, 2) * (1 if banco[i]["valor"] > 0 else -1)
    for i in data_div:                                  # banco compensou dias depois
        banco[i]["data"] += timedelta(days=rnd.randint(7, 9))
    for i in sem_doc:                                   # banco sem nº de documento
        banco[i]["documento"] = ""
    for j, i in enumerate(dups, 1):                     # lançamento duplicado no ERP
        erp.append({**erp[i], "id_lancamento": f"L{N + j:05d}"})
    banco = [b for k, b in enumerate(banco) if k not in set(ausentes)]   # ausentes no extrato
    tarifas = [("TARIFA MANUTENCAO CONTA", 49.9), ("IOF OPERACAO", 31.27), ("TARIFA PIX", 12.5),
               ("JUROS CHEQUE ESPECIAL", 88.14), ("TARIFA TED", 17.8)]
    for j, (d, v) in enumerate(tarifas, 1):             # só o banco conhece
        banco.append({"id_extrato": f"B{N + j:05d}", "data": base + timedelta(days=rnd.randint(0, 29)),
                      "documento": "", "descricao": d, "valor": -v})

    docs = lambda ix: [f"DOC{100000 + i + 1}" for i in ix]
    ajustes = pd.DataFrame({
        "documento": docs(val_div[:2] + ausentes[:1] + [0, 1, 2]),
        "motivo": ["Desconto financeiro aprovado", "Juros de mora negociados",
                   "Pagamento em trânsito (compensa em D+1)"] + ["Ajuste de arredondamento"] * 3,
        "aprovado_por": ["tesouraria"] * 6, "data_aprovacao": ["2026-11-30"] * 6})

    erp_df = pd.DataFrame(erp).sort_values(["data", "id_lancamento"])
    ban_df = pd.DataFrame(banco).sort_values(["data", "id_extrato"])
    destino.mkdir(parents=True, exist_ok=True)
    erp_df.to_csv(destino / "erp.csv", index=False)
    ban_df.to_csv(destino / "extrato.csv", index=False)
    ajustes.to_csv(destino / "ajustes.csv", index=False)
    with pd.ExcelWriter(destino / "planilha_financeira.xlsx") as w:
        erp_df.to_excel(w, sheet_name="ERP", index=False)
        ban_df.to_excel(w, sheet_name="Extrato", index=False)
        ajustes.to_excel(w, sheet_name="Ajustes", index=False)
    print(f"ERP: {len(erp_df)} · Extrato: {len(ban_df)} · Ajustes: {len(ajustes)} → {destino}")


if __name__ == "__main__":
    gerar(Path(__file__).resolve().parent.parent / "data")
