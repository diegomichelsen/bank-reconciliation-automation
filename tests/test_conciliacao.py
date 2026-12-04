import pandas as pd
import pytest

from src.conciliacao import (APROX, AUS_BANCO, AUS_ERP, CONC, DATA, DUP, VALOR,
                             Config, conciliar)

CFG = Config()


def erp(*itens):
    return pd.DataFrame([{"id_lancamento": f"L{i}", "documento": d, "data": pd.Timestamp(dt),
                          "parte": "X", "descricao": "d", "valor_assinado": v}
                         for i, (d, dt, v) in enumerate(itens)])


def banco(*itens):
    return pd.DataFrame([{"id_extrato": f"B{i}", "documento": d, "data": pd.Timestamp(dt),
                          "descricao": "d", "valor": v} for i, (d, dt, v) in enumerate(itens)])


def status(e, b):
    return conciliar(e, b, CFG)["status"].tolist()


def test_conciliado_por_documento():
    assert status(erp(("A1", "2026-11-01", -100.0)), banco(("A1", "2026-11-02", -100.0))) == [CONC]


def test_valor_divergente():
    assert status(erp(("A1", "2026-11-01", -100.0)), banco(("A1", "2026-11-01", -90.0))) == [VALOR]


def test_data_divergente():
    assert status(erp(("A1", "2026-11-01", -100.0)), banco(("A1", "2026-11-12", -100.0))) == [DATA]


def test_aproximacao_sem_documento():
    assert status(erp(("A1", "2026-11-01", 250.55)), banco(("", "2026-11-03", 250.55))) == [APROX]


def test_duplicado_no_erp():
    e = erp(("A1", "2026-11-01", -100.0), ("A1", "2026-11-01", -100.0))
    assert sorted(status(e, banco(("A1", "2026-11-01", -100.0)))) == sorted([CONC, DUP])


def test_ausentes_nos_dois_lados():
    res = status(erp(("A1", "2026-11-01", -100.0)), banco(("", "2026-11-01", -49.9)))
    assert sorted(res) == sorted([AUS_BANCO, AUS_ERP])


def test_um_lancamento_do_banco_nao_casa_duas_vezes():
    e = erp(("", "2026-11-01", 80.0), ("", "2026-11-01", 80.0))
    assert sorted(status(e, banco(("", "2026-11-01", 80.0)))) == sorted([APROX, AUS_BANCO])
