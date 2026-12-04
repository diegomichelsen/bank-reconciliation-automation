# 🏦 Bank Reconciliation Automation

[![Conciliação diária](https://github.com/diegomichelsen/bank-reconciliation-automation/actions/workflows/conciliacao-diaria.yml/badge.svg)](https://github.com/diegomichelsen/bank-reconciliation-automation/actions)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Testes](https://img.shields.io/badge/testes-7%20passando-2ea44f)
![Licença](https://img.shields.io/badge/licença-MIT-blue)

> **EN:** Python pipeline that reconciles ERP entries against bank statements every day, flags discrepancies by severity, delivers an Excel report and alerts, and publishes the results to a visual dashboard. Scheduled with GitHub Actions, covered by automated tests. Demo data is fictional.

**PT-BR:** Automação em Python que concilia **ERP × extrato bancário** todos os dias, classifica divergências por severidade, entrega relatório em Excel, e-mail e alerta, e publica o resultado em um **painel visual** onde você clica em ▶ e acompanha o processo rodar.

![Demonstração do painel rodando a conciliação](docs/demo.gif)

### 👉 [Abrir o painel ao vivo](https://diegomichelsen.github.io/bank-reconciliation-automation/)

> Dados 100% fictícios. Para uso real, basta apontar as fontes de dados para o ERP e o banco da empresa (veja [Do demo à produção](#do-demo-à-produção)).

---

## Sumário
[Problema](#o-problema) · [Resultados](#resultados-da-demonstração) · [Arquitetura](#arquitetura) · [Regras de negócio](#regras-de-negócio) · [Qualidade](#qualidade-e-confiabilidade) · [Como rodar](#rodando-na-sua-máquina) · [Google Planilhas](#usando-o-google-planilhas) · [Configuração](#configuração) · [Publicação](#publicação) · [Produção](#do-demo-à-produção) · [Roadmap](#roadmap)

## O problema
Em muitas empresas, a conferência entre o extrato bancário e o ERP é feita **à mão, em planilhas**: consome horas por dia, depende de pessoas-chave, gera erro de digitação e faz as divergências aparecerem tarde, perto do fechamento. Esta automação transforma o processo em uma rotina **diária, auditável e testada**, que entrega ao financeiro só o que precisa de decisão.

## Resultados da demonstração
| Indicador | Valor |
|---|---|
| Registros processados | **809** (ERP 404 · extrato 399 · ajustes 6) |
| Conciliados | **383** (**93,6%**): 351 por documento + 32 por aproximação |
| Divergências pendentes | **23**, com **R$ 50.573,96** em risco, ordenadas por impacto |
| Justificadas pela tesouraria | **3** (não entram como pendentes) |
| Tempo de execução | **~0,2 s** (o processo manual equivalente leva horas) |

## Arquitetura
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

| Camada | Responsabilidade | Onde |
|---|---|---|
| **Ingestão** | ler CSV/URL e validar colunas, datas e valores | `src/conciliacao.py` → `carregar`, `validar` |
| **Regras** | conciliar em 2 passos e classificar | `conciliar`, `aplicar_ajustes`, `resumir` |
| **Entrega** | Excel formatado, e-mail, alerta Slack | `exportar_excel`, `enviar_email`, `alertar_slack` |
| **Observabilidade** | log com tempo por etapa e eventos no JSON | classe `Execucao` |
| **Apresentação** | painel que reproduz a execução | `docs/index.html` + `docs/resultado.json` |
| **Orquestração** | agendamento, testes e publicação | `.github/workflows/conciliacao-diaria.yml` |

## Regras de negócio
| Resultado | Quando acontece |
|---|---|
| **Conciliado** | mesmo documento, mesmo valor (tolerância R$ 0,01), data dentro de 3 dias |
| **Conciliado (aproximação)** | banco sem nº de documento; casa por valor idêntico + data próxima |
| **Valor divergente** | mesmo documento, valores diferentes |
| **Data divergente** | mesmo documento e valor, datas distantes demais |
| **Duplicado no ERP** | mesmo documento + valor lançado duas vezes |
| **Ausente no extrato** | existe no ERP, o banco não tem (ex.: pagamento não compensado) |
| **Ausente no ERP** | existe no banco, o ERP não tem (ex.: tarifas, IOF) |

- **Justificativas:** divergências listadas em `ajustes.csv` (aprovadas pela tesouraria) aparecem como *justificadas* e não contam como pendentes.
- **Severidade:** alta, média ou baixa, calculada pelo tipo e pelo valor da divergência.
- **Valor em risco:** soma do impacto financeiro das pendências, usada para priorizar.
- **Integridade:** um lançamento do banco nunca é conciliado duas vezes.

## Qualidade e confiabilidade
- **7 testes automatizados** (`pytest`) cobrindo conciliação exata, aproximação, valor e data divergentes, duplicidade, ausências nos dois lados e reutilização de lançamento.
- **CI:** os testes rodam antes de cada execução agendada. Se falharem, a conciliação não roda.
- **Validação de entrada:** colunas obrigatórias e linhas inválidas são tratadas e registradas no log.
- **Reprodutibilidade:** dados de demonstração gerados com seed fixa (`src/gerar_dados.py`).
- **Segurança básica:** nenhuma credencial no código; tudo por variável de ambiente ou *secret* do GitHub.
- **Degradação segura:** sem credenciais, e-mail e Slack operam em modo simulado e o job não falha.

## Estrutura do repositório
```
├── src/
│   ├── gerar_dados.py          # dados fictícios reprodutíveis (seed fixa)
│   └── conciliacao.py          # pipeline: leitura → conciliação → entrega
├── tests/test_conciliacao.py   # testes das regras de negócio
├── data/                       # erp.csv · extrato.csv · ajustes.csv · planilha_financeira.xlsx
├── docs/                       # painel (index.html), resultado.json e demo.gif
└── .github/workflows/          # execução diária + testes
```

## Rodando na sua máquina
Pré-requisito: Python 3.10+.
```bash
git clone https://github.com/diegomichelsen/bank-reconciliation-automation.git
cd bank-reconciliation-automation
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest

python -m src.gerar_dados          # (opcional) regera os dados fictícios
python -m src.conciliacao          # roda a automação
python -m pytest -q                # roda os testes
```
Depois abra `docs/index.html` (duplo clique) e clique em **▶ Executar**.

## Usando o Google Planilhas
1. Em sheets.google.com: **Arquivo → Importar → Upload** → `data/planilha_financeira.xlsx` (abas ERP, Extrato, Ajustes).
2. Para o Python ler direto da planilha, em cada aba use **Arquivo → Compartilhar → Publicar na Web → CSV** e defina:
```bash
export FONTE_ERP="https://docs.google.com/.../pub?gid=0&output=csv"
export FONTE_EXTRATO="https://docs.google.com/.../pub?gid=123&output=csv"
export FONTE_AJUSTES="https://docs.google.com/.../pub?gid=456&output=csv"
```
> Para dados reais, prefira uma API autenticada, e não publicação pública.

## Configuração
| Variável | Para quê | Padrão |
|---|---|---|
| `FONTE_ERP` · `FONTE_EXTRATO` · `FONTE_AJUSTES` | caminho ou URL dos CSVs | `data/*.csv` |
| `TOLERANCIA_VALOR` · `TOLERANCIA_DIAS` | regras de casamento | `0.01` · `3` |
| `SMTP_HOST` `SMTP_USUARIO` `SMTP_SENHA` `EMAIL_DESTINATARIOS` | envio real de e-mail | simulado |
| `SLACK_WEBHOOK_URL` (*secret* no GitHub) | alerta real no Slack | simulado |

## Publicação
1. **Settings → Pages**: Branch `main`, pasta `/docs`.
2. **Settings → Actions → General → Workflow permissions**: *Read and write*.
3. **Actions → Conciliação diária → Run workflow** para testar. Depois roda sozinho todo dia às 08:00 (Brasília), executa os testes, concilia e atualiza o painel.

## Do demo à produção
Este projeto demonstra o processo ponta a ponta com dados fictícios. Para uso corporativo, os próximos passos naturais são:

| Hoje (demo) | Em produção |
|---|---|
| CSV local ou planilha publicada | API/exportação do ERP e do banco (OFX, CNAB ou API bancária) |
| Resultado em `resultado.json` | Banco de dados com histórico e trilha de auditoria |
| E-mail e Slack simulados | Credenciais reais em cofre de segredos |
| Painel estático | Painel com autenticação e aprovação de justificativas |
| GitHub Actions | Orquestrador da empresa (Airflow, cron em servidor ou nuvem) |

## Roadmap
- [ ] Leitura de OFX/CNAB e APIs bancárias
- [ ] Múltiplas contas e moedas
- [ ] Banco de dados para histórico e auditoria
- [ ] Aprovação de justificativas pelo painel
- [ ] Alertas por severidade (só o que for crítico)

## Autor
**Diego Michelsen**. Projeto de portfólio em automação de processos financeiros com Python.
[GitHub](https://github.com/diegomichelsen)
