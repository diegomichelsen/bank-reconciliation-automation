# 🏦 Bank Reconciliation Automation

**Conciliação diária entre ERP e extrato bancário, com divergências classificadas por severidade e valor em risco.**

[![Conciliação diária](https://github.com/diegomichelsen/bank-reconciliation-automation/actions/workflows/conciliacao-diaria.yml/badge.svg)](https://github.com/diegomichelsen/bank-reconciliation-automation/actions)
[![Testes](https://github.com/diegomichelsen/bank-reconciliation-automation/actions/workflows/testes.yml/badge.svg)](https://github.com/diegomichelsen/bank-reconciliation-automation/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Testes](https://img.shields.io/badge/testes-10%20passando-2ea44f)
![Licença](https://img.shields.io/badge/licença-MIT-blue)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)
![Excel](https://img.shields.io/badge/Excel-217346)
![Slack](https://img.shields.io/badge/Slack-4A154B)

👉 **[Demo ao vivo](https://diegomichelsen.github.io/bank-reconciliation-automation/)** · [Arquitetura](docs/arquitetura.md) · [Regras e resultados](docs/regras.md) · [Operação](docs/operacao.md)

![Demonstração: Painel rodando a conciliação passo a passo](docs/demo.gif)

> **EN** · Daily reconciliation of ERP entries against bank statements: two-pass matching, discrepancies ranked by severity, Excel report, alerts and a visual dashboard. All demo data is fictional.

## 🔎 Problema

A conferência entre o extrato bancário e o ERP costuma ser feita à mão, em planilhas. Consome horas por dia, depende de pessoas-chave e mostra as divergências tarde, perto do fechamento.

## 💡 Solução

- **Conciliação em dois passos:** primeiro pelo número do documento, depois por valor e data próxima.
- **Divergências priorizadas:** tipo, severidade e valor em risco.
- **Justificativas da tesouraria:** ajustes aprovados não contam como pendência.
- **Entrega pronta:** Excel, e-mail, alerta no Slack e painel.

## 📊 Resultados

Execução com dados fictícios:

| Indicador | Resultado |
|---|---|
| Registros processados | **809** |
| Taxa de conciliação | **93,6%** (383 conciliados) |
| Divergências pendentes | **23**, com R$ 50.573,96 em risco |
| Testes automatizados | **10** |

Tabela completa em [docs/regras.md](docs/regras.md).

## 🏗️ Arquitetura

```mermaid
flowchart LR
  A[Agendador<br/>GitHub Actions 08:00] --> B[Leitura + validação<br/>ERP · extrato · ajustes]
  B --> C[Passo 1<br/>casa por nº do documento]
  C --> D[Passo 2<br/>sem doc: valor + data ±3 dias]
  D --> E[Classificação<br/>+ justificativas + severidade]
  E --> F[Excel · e-mail · Slack]
  E --> G[resultado.json]
  G --> H[Painel HTML<br/>GitHub Pages]
```

Camadas, arquivos e decisões de qualidade em [docs/arquitetura.md](docs/arquitetura.md).

## 🚀 Como rodar

```bash
git clone https://github.com/diegomichelsen/bank-reconciliation-automation.git
cd bank-reconciliation-automation
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m src.conciliacao   # conciliação e painel
python -m pytest            # testes
```

O painel fica em `docs/index.html` e funciona offline. Configuração e publicação em [docs/operacao.md](docs/operacao.md).

## 📚 Documentação

| Documento | Conteúdo |
|---|---|
| [Arquitetura](docs/arquitetura.md) | camadas, estrutura do repositório, qualidade e confiabilidade |
| [Regras e resultados](docs/regras.md) | regras de negócio, critérios e resultados completos |
| [Operação](docs/operacao.md) | instalação, configuração, publicação e caminho até a produção |
| [Contexto](docs/contexto.md) | o problema em detalhe e a visão geral (PT e EN) |
| [Segurança](SECURITY.md) | como avisar uma falha e o que protege o projeto |
| [Como contribuir](CONTRIBUTING.md) | ambiente, verificações e padrão de commits |
| [Changelog](CHANGELOG.md) | histórico de mudanças |

## 🗺️ Roadmap
- [ ] Leitura de OFX/CNAB e APIs bancárias
- [ ] Múltiplas contas e moedas
- [ ] Banco de dados para histórico e auditoria
- [ ] Aprovação de justificativas pelo painel
- [ ] Alertas por severidade (só o que for crítico)

## 👤 Licença e autor

Distribuído sob a licença [MIT](LICENSE). Os dados de demonstração são fictícios.

**Diego Michelsen** · [Portfólio](https://diegomichelsen.github.io/) · [LinkedIn](https://www.linkedin.com/in/diegomichelsen/)
