"""Pipeline de conciliação bancária (ERP × extrato).

Uso:
    python -m src.conciliacao              # roda tudo
    python -m src.conciliacao --sem-envio  # não envia e-mail nem Slack

Etapas: leitura → validação → conciliação (2 passos) → entrega.
Gera: output/conciliacao.xlsx, output/email_preview.html, docs/resultado.json
(e embute o mesmo JSON em docs/index.html para o painel abrir até offline).
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import platform
import re
import smtplib
import sys
import time
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
VERSAO = "1.0.0"
log = logging.getLogger("conciliacao")

CONC, APROX = "Conciliado", "Conciliado (aproximação)"
VALOR, DATA, DUP = "Valor divergente", "Data divergente", "Duplicado no ERP"
AUS_BANCO, AUS_ERP = "Ausente no extrato", "Ausente no ERP"
CONCILIADOS = {CONC, APROX}
COLUNAS = {
    "erp": {"id_lancamento", "documento", "data", "tipo", "parte", "descricao", "centro_custo", "valor"},
    "extrato": {"id_extrato", "data", "documento", "descricao", "valor"},
    "ajustes": {"documento", "motivo"},
}


@dataclass(frozen=True)
class Config:
    """Tudo configurável por variável de ambiente (12-factor). Fontes aceitam caminho OU URL."""
    erp: str = os.getenv("FONTE_ERP", str(RAIZ / "data" / "erp.csv"))
    extrato: str = os.getenv("FONTE_EXTRATO", str(RAIZ / "data" / "extrato.csv"))
    ajustes: str = os.getenv("FONTE_AJUSTES", str(RAIZ / "data" / "ajustes.csv"))
    saida: Path = RAIZ / "output"
    painel: Path = RAIZ / "docs"
    tolerancia_valor: float = float(os.getenv("TOLERANCIA_VALOR", "0.01"))
    tolerancia_dias: int = int(os.getenv("TOLERANCIA_DIAS", "3"))
    slack_webhook: str = os.getenv("SLACK_WEBHOOK_URL", "")
    smtp_host: str = os.getenv("SMTP_HOST", "")
    smtp_usuario: str = os.getenv("SMTP_USUARIO", "")
    smtp_senha: str = os.getenv("SMTP_SENHA", "")
    email_para: str = os.getenv("EMAIL_DESTINATARIOS", "financeiro@exemplo.com")


class Execucao:
    """Registra eventos e tempo de cada etapa (alimenta log, JSON e painel)."""

    def __init__(self) -> None:
        self.t0 = time.perf_counter()
        self.eventos: list[dict] = []
        self.etapas: list[dict] = []
        self._etapa = "gatilho"

    def evento(self, msg: str, nivel: str = "info") -> None:
        getattr(log, "warning" if nivel == "aviso" else "info")(msg)
        self.eventos.append({"t": round(time.perf_counter() - self.t0, 3),
                             "etapa": self._etapa, "nivel": nivel, "msg": msg})

    @contextmanager
    def etapa(self, nome: str):
        self._etapa, ini = nome, time.perf_counter()
        try:
            yield
        finally:
            self.etapas.append({"id": nome, "ms": round((time.perf_counter() - ini) * 1000, 1)})


# ───────────────────────── 1. Leitura e validação ─────────────────────────
def carregar(cfg: Config, ex: Execucao) -> dict[str, pd.DataFrame]:
    dados = {}
    for nome, origem in (("erp", cfg.erp), ("extrato", cfg.extrato), ("ajustes", cfg.ajustes)):
        df = pd.read_csv(origem, dtype={"documento": "string"})
        df["documento"] = df["documento"].fillna("").astype(str).str.strip().str.upper()
        dados[nome] = validar(df, nome, ex)
        ex.evento(f"{nome}: {len(dados[nome])} registros carregados ({Path(str(origem)).name})")
    erp = dados["erp"]
    erp["valor_assinado"] = erp["valor"].where(erp["tipo"] != "Saída", -erp["valor"])
    return dados


def validar(df: pd.DataFrame, nome: str, ex: Execucao) -> pd.DataFrame:
    faltando = COLUNAS[nome] - set(df.columns)
    if faltando:
        raise ValueError(f"Fonte '{nome}' sem as colunas: {sorted(faltando)}")
    if nome != "ajustes":
        df["data"] = pd.to_datetime(df["data"], errors="coerce")
        df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
        invalidos = df["data"].isna() | df["valor"].isna()
        if invalidos.any():
            ex.evento(f"{nome}: {int(invalidos.sum())} linhas inválidas descartadas", "aviso")
            df = df[~invalidos]
    return df.reset_index(drop=True)


# ───────────────────────── 2. Conciliação ─────────────────────────
def _linha(status, e=None, b=None, criterio=""):
    ref = e or b
    return {
        "status": status, "documento": ref["documento"] or "(sem doc)",
        "id_lancamento": e["id_lancamento"] if e else "", "id_extrato": b["id_extrato"] if b else "",
        "data_erp": e["data"] if e else None, "data_banco": b["data"] if b else None,
        "parte": e["parte"] if e else "", "descricao": ref["descricao"],
        "valor_erp": e["valor_assinado"] if e else None, "valor_banco": b["valor"] if b else None,
        "diferenca": round(b["valor"] - e["valor_assinado"], 2) if e and b else None,
        "criterio": criterio,
    }


def conciliar(erp: pd.DataFrame, banco: pd.DataFrame, cfg: Config = Config()) -> pd.DataFrame:
    """Passo 1: casa pelo nº do documento. Passo 2: sem documento, casa por valor + data (± dias)."""
    linhas, usados_b, vistos = [], set(), set()
    por_doc = {b["documento"]: b for b in banco.to_dict("records") if b["documento"]}
    pendentes = []

    for e in erp.to_dict("records"):
        chave = (e["documento"], e["valor_assinado"])
        if e["documento"] and chave in vistos:                       # duplicidade
            linhas.append(_linha(DUP, e, None, "documento + valor repetidos"))
            continue
        vistos.add(chave)
        b = por_doc.get(e["documento"]) if e["documento"] else None
        if b is None or b["id_extrato"] in usados_b:
            pendentes.append(e)
            continue
        usados_b.add(b["id_extrato"])
        dif = abs(b["valor"] - e["valor_assinado"])
        dias = abs((b["data"] - e["data"]).days)
        if dif > cfg.tolerancia_valor:
            linhas.append(_linha(VALOR, e, b, "documento"))
        elif dias > cfg.tolerancia_dias:
            linhas.append(_linha(DATA, e, b, f"documento · {dias} dias de diferença"))
        else:
            linhas.append(_linha(CONC, e, b, "documento"))

    pool: dict[float, list[dict]] = {}
    for b in banco.to_dict("records"):
        if b["id_extrato"] not in usados_b:
            pool.setdefault(round(b["valor"], 2), []).append(b)
    for e in pendentes:
        cands = [b for b in pool.get(round(e["valor_assinado"], 2), [])
                 if abs((b["data"] - e["data"]).days) <= cfg.tolerancia_dias]
        if cands:
            b = min(cands, key=lambda x: abs((x["data"] - e["data"]).days))
            pool[round(b["valor"], 2)].remove(b)
            usados_b.add(b["id_extrato"])
            linhas.append(_linha(APROX, e, b, "valor + data"))
        else:
            linhas.append(_linha(AUS_BANCO, e, None, "sem correspondente no extrato"))
    for restantes in pool.values():
        for b in restantes:
            linhas.append(_linha(AUS_ERP, None, b, "sem correspondente no ERP"))
    return pd.DataFrame(linhas)


def aplicar_ajustes(res: pd.DataFrame, ajustes: pd.DataFrame) -> pd.DataFrame:
    motivos = dict(zip(ajustes["documento"], ajustes["motivo"]))
    pend = ~res["status"].isin(CONCILIADOS)
    res["motivo"] = res["documento"].map(motivos).where(pend)
    res["justificada"] = res["motivo"].notna()
    return res


def _severidade(r) -> str:
    if r["status"] in (AUS_BANCO, DUP) or (r["status"] == VALOR and abs(r["diferenca"]) > 500):
        return "alta"
    return "baixa" if r["status"] == DATA else "média"


def _risco(r) -> float:
    if r["status"] == VALOR:
        return abs(r["diferenca"])
    return abs(r["valor_erp"] if pd.notna(r["valor_erp"]) else r["valor_banco"])


def resumir(res: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    div = res[~res["status"].isin(CONCILIADOS)].copy()
    div["severidade"] = div.apply(_severidade, axis=1)
    div["risco"] = div.apply(_risco, axis=1)
    pend = div[~div["justificada"]]
    n_conc = int(res["status"].isin(CONCILIADOS).sum())
    kpis = {
        "conciliados": n_conc,
        "conciliados_por_documento": int((res["status"] == CONC).sum()),
        "conciliados_por_aproximacao": int((res["status"] == APROX).sum()),
        "divergencias_total": len(div), "divergencias": len(pend),
        "justificadas": int(div["justificada"].sum()),
        "taxa_conciliacao": round(n_conc / max(len(res), 1) * 100, 1),
        "valor_em_risco": round(float(pend["risco"].sum()), 2),
    }
    div = div.sort_values(["justificada", "risco"], ascending=[True, False])
    return kpis, div


# ───────────────────────── 3. Entrega ─────────────────────────
def exportar_excel(res, div, kpis, cfg) -> Path:
    cfg.saida.mkdir(parents=True, exist_ok=True)
    caminho = cfg.saida / "conciliacao.xlsx"
    resumo = pd.DataFrame({"Indicador": ["Conciliados", "Divergências pendentes", "Justificadas",
                                         "Taxa de conciliação (%)", "Valor em risco (R$)"],
                           "Valor": [kpis["conciliados"], kpis["divergencias"], kpis["justificadas"],
                                     kpis["taxa_conciliacao"], kpis["valor_em_risco"]]})
    cols = ["documento", "status", "parte", "descricao", "data_erp", "data_banco",
            "valor_erp", "valor_banco", "diferenca", "criterio"]
    with pd.ExcelWriter(caminho, engine="openpyxl") as w:
        resumo.to_excel(w, sheet_name="Resumo", index=False)
        div[cols + ["severidade", "justificada", "motivo"]].to_excel(w, sheet_name="Divergencias", index=False)
        res[res["status"].isin(CONCILIADOS)][cols].to_excel(w, sheet_name="Conciliados", index=False)
        from openpyxl.styles import Alignment, Font, PatternFill
        for ws in w.book.worksheets:
            for c in ws[1]:
                c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="3A4FD8")
                c.alignment = Alignment(vertical="center")
            ws.freeze_panes = "A2"
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(max(len(str(c.value or "")) for c in col) + 3, 42)
    return caminho


def _html_email(kpis, div) -> str:
    linhas = "".join(f"<tr><td>{r.documento}</td><td>{r.status}</td><td>R$ {r.risco:,.2f}</td></tr>"
                     for r in div[~div["justificada"]].head(10).itertuples())
    return (f"<h2>Conciliação bancária · {datetime.now():%d/%m/%Y}</h2>"
            f"<p><b>{kpis['conciliados']}</b> conciliados ({kpis['taxa_conciliacao']}%) · "
            f"<b>{kpis['divergencias']}</b> divergências pendentes · "
            f"valor em risco <b>R$ {kpis['valor_em_risco']:,.2f}</b></p>"
            f"<h3>Maiores divergências</h3><table border=1 cellpadding=6>"
            f"<tr><th>Documento</th><th>Tipo</th><th>Valor</th></tr>{linhas}</table>")


def enviar_email(html, anexo: Path, cfg: Config, enviar: bool) -> str:
    cfg.saida.mkdir(parents=True, exist_ok=True)
    (cfg.saida / "email_preview.html").write_text(html, encoding="utf-8")
    if not (enviar and cfg.smtp_host):
        return "simulado (sem SMTP_HOST) · veja output/email_preview.html"
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = "Conciliação bancária diária", cfg.smtp_usuario, cfg.email_para
    msg.set_content("Veja o relatório em anexo.")
    msg.add_alternative(html, subtype="html")
    msg.add_attachment(anexo.read_bytes(), maintype="application", subtype="vnd.ms-excel", filename=anexo.name)
    with smtplib.SMTP_SSL(cfg.smtp_host, 465, timeout=30) as s:
        s.login(cfg.smtp_usuario, cfg.smtp_senha)
        s.send_message(msg)
    return f"enviado para {cfg.email_para}"


def alertar_slack(kpis, cfg: Config, enviar: bool) -> str:
    if not (enviar and cfg.slack_webhook):
        return "simulado (sem SLACK_WEBHOOK_URL)"
    texto = (f":warning: Conciliação: {kpis['divergencias']} divergências pendentes "
             f"(R$ {kpis['valor_em_risco']:,.2f} em risco)")
    req = urllib.request.Request(cfg.slack_webhook, json.dumps({"text": texto}).encode(),
                                 {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=15)
    return "publicado no Slack"


# ───────────────────────── Orquestração ─────────────────────────
def _num(x):
    return None if pd.isna(x) else round(float(x), 2)


def _data(x):
    return None if pd.isna(x) else pd.Timestamp(x).strftime("%d/%m/%Y")


def executar(cfg: Config, enviar: bool = True) -> dict:
    ex = Execucao()
    ex.evento(f"job conciliacao.py iniciado (v{VERSAO})")
    with ex.etapa("leitura"):
        dados = carregar(cfg, ex)
    with ex.etapa("conciliacao"):
        res = aplicar_ajustes(conciliar(dados["erp"], dados["extrato"], cfg), dados["ajustes"])
        kpis, div = resumir(res)
        ex.evento(f"passo 1 (documento): {kpis['conciliados_por_documento']} conciliados")
        ex.evento(f"passo 2 (valor + data): {kpis['conciliados_por_aproximacao']} conciliados por aproximação")
        ex.evento(f"{kpis['divergencias_total']} divergências, {kpis['justificadas']} já justificadas pela tesouraria", "aviso")
    with ex.etapa("entrega"):
        xlsx = exportar_excel(res, div, kpis, cfg)
        ex.evento(f"{xlsx.name} gerado ({xlsx.stat().st_size // 1024} KB)")
        st_mail = enviar_email(_html_email(kpis, div), xlsx, cfg, enviar)
        ex.evento(f"e-mail: {st_mail}")
        st_slack = alertar_slack(kpis, cfg, enviar)
        ex.evento(f"slack: {st_slack}")

    lidos = {k: len(v) for k, v in dados.items()}
    kpis["registros_lidos"] = sum(lidos.values())
    duracao = round(time.perf_counter() - ex.t0, 3)
    ex.evento(f"job finalizado em {duracao} s")
    payload = {
        "meta": {"gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "versao": VERSAO,
                 "ambiente": "demo (dados fictícios)", "python": platform.python_version(),
                 "duracao_s": duracao, "tolerancia_valor": cfg.tolerancia_valor,
                 "tolerancia_dias": cfg.tolerancia_dias},
        "fontes": [{"nome": "ERP / Sistema", "arquivo": "erp.csv", "registros": lidos["erp"]},
                   {"nome": "Extrato bancário", "arquivo": "extrato.csv", "registros": lidos["extrato"]},
                   {"nome": "Planilha de ajustes", "arquivo": "ajustes.csv", "registros": lidos["ajustes"]}],
        "kpis": kpis,
        "por_status": res["status"].value_counts().to_dict(),
        "etapas": ex.etapas,
        "divergencias": [{
            "documento": r.documento, "tipo": r.status, "severidade": r.severidade, "parte": r.parte,
            "descricao": r.descricao, "erp": _num(r.valor_erp), "banco": _num(r.valor_banco),
            "diferenca": _num(r.diferenca), "data_erp": _data(r.data_erp), "data_banco": _data(r.data_banco),
            "justificada": bool(r.justificada), "motivo": r.motivo if isinstance(r.motivo, str) else ""}
            for r in div.itertuples()],
        "entregas": [{"nome": "Relatório", "detalhe": f"{xlsx.name} · {xlsx.stat().st_size // 1024} KB", "status": "gerado"},
                     {"nome": "E-mail", "detalhe": st_mail.split(" · ")[0], "status": "ok"},
                     {"nome": "Alerta", "detalhe": st_slack, "status": "ok"}],
        "eventos": ex.eventos,
    }
    publicar_painel(cfg, payload)
    return payload


def publicar_painel(cfg: Config, payload: dict) -> None:
    cfg.painel.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(payload, ensure_ascii=False)
    (cfg.painel / "resultado.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    html = cfg.painel / "index.html"
    if html.exists():  # embute o JSON no HTML: o painel funciona até com duplo clique (sem servidor)
        bloco = ('<!--DATA_START-->\n<script id="embedded" type="application/json">'
                 + texto.replace("</", "<\\/") + "</script>\n<!--DATA_END-->")
        html.write_text(re.sub(r"<!--DATA_START-->.*?<!--DATA_END-->", lambda m: bloco,
                               html.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Conciliação bancária ERP × extrato")
    ap.add_argument("--sem-envio", action="store_true", help="não envia e-mail/Slack")
    args = ap.parse_args(argv)
    cfg = Config()
    cfg.saida.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(cfg.saida / "execucao.log", encoding="utf-8")])
    try:
        executar(cfg, enviar=not args.sem_envio)
        return 0
    except Exception:
        log.exception("Falha na conciliação")
        return 1


if __name__ == "__main__":
    sys.exit(main())
