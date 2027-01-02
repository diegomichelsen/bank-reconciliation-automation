# Contexto do projeto

[← Voltar ao README](../README.md)

## Visão geral

**PT-BR:** Automação em Python que concilia **ERP × extrato bancário** todos os dias, classifica divergências por severidade, entrega relatório em Excel, e-mail e alerta, e publica o resultado em um **painel visual** onde você clica em ▶ e acompanha o processo rodar.

> **EN:** Python pipeline that reconciles ERP entries against bank statements every day, flags discrepancies by severity, delivers an Excel report and alerts, and publishes the results to a visual dashboard. Scheduled with GitHub Actions, covered by automated tests. Demo data is fictional.

> Dados 100% fictícios. Para uso real, basta apontar as fontes de dados para o ERP e o banco da empresa (veja [Do demo à produção](operacao.md#do-demo-à-produção)).

## O problema
Em muitas empresas, a conferência entre o extrato bancário e o ERP é feita **à mão, em planilhas**: consome horas por dia, depende de pessoas-chave, gera erro de digitação e faz as divergências aparecerem tarde, perto do fechamento. Esta automação transforma o processo em uma rotina **diária, auditável e testada**, que entrega ao financeiro só o que precisa de decisão.
