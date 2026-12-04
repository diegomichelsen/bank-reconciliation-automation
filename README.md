# 🏦 Conciliação Bancária Automatizada

[![Conciliação diária](https://github.com/diegomichelsen/contabilidade/actions/workflows/conciliacao-diaria.yml/badge.svg)](https://github.com/diegomichelsen/contabilidade/actions)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Testes](https://img.shields.io/badge/testes-7%20passando-2ea44f)
![Licença](https://img.shields.io/badge/licença-MIT-blue)

Automação em **Python** que concilia **ERP × extrato bancário** todos os dias, aponta divergências, gera relatório em Excel, envia e-mail e alerta no Slack, e publica o resultado em um **painel visual** onde você clica em ▶ e acompanha o processo rodar.

![Demonstração do painel rodando a conciliação](docs/demo.gif)

### 👉 [Ver o painel ao vivo](https://diegomichelsen.github.io/contabilidade/)

> Dados 100% fictícios. Troque as fontes por dados reais e o projeto vira rotina de produção.

## O problema
Muitas empresas ainda conferem extrato × ERP **à mão, em planilhas**: horas por dia, risco de erro e divergências descobertas tarde demais. Aqui o processo roda sozinho, com regras explícitas, testes automatizados e rastreabilidade.

## Resultado da execução (dados de demonstração)
| Indicador | Valor |
|---|---|
| Registros lidos | **809** (ERP 404 · extrato 399 · ajustes 6) |
| Conciliados | **383** (93,6%): 351 por documento + 32 por aproximação |
| Divergências pendentes | **23** · R$ 50.573,96 em risco |
| Justificadas pela tesouraria | **3** |
| Tempo de execução | **~0,2 s** (processo manual estimado em horas) |

## Como funciona
```mermaid
flowchart LR
  A[Agendador<br/>GitHub Actions 08:00] --> B[Leitura + validação<br/>ERP · extrato · ajustes]
  B --> C[Passo 1<br/>casa por nº do documento]
  C --> D[Passo 2<br/>sem doc: valor + data ±3 dias]
  D --> E[Classifica divergências<br/>+ aplica justificativas]
  E --> F[Excel · e-mail · Slack]
  E --> G[resultado.json → Painel HTML]
```

### Regras de negócio
| Resultado | Quando acontece |
|---|---|
| Conciliado | mesmo documento, mesmo valor (tolerância R$ 0,01), data dentro de 3 dias |
| Conciliado (aproximação) | banco sem nº de documento; casa por valor idêntico + data próxima |
| Valor divergente | mesmo documento, valores diferentes |
| Data divergente | mesmo documento e valor, mas datas distantes demais |
| Duplicado no ERP | mesmo documento + valor lançado duas vezes |
| Ausente no extrato | existe no ERP, o banco não tem (ex.: pagamento não compensado) |
| Ausente no ERP | existe no banco, o ERP não tem (ex.: tarifas, IOF) |

Divergências com justificativa em `ajustes.csv` (aprovadas pela tesouraria) aparecem como **justificadas** e não contam como pendentes. Severidade (alta, média, baixa) e valor em risco são calculados automaticamente.

## Destaques técnicos
- **Pipeline em etapas** com tempo e log de cada uma, e dados validados antes de conciliar.
- **Conciliação em 2 passos**, com regra de aproximação e proteção contra casar o mesmo lançamento duas vezes.
- **7 testes automatizados** das regras de negócio (`pytest`), executados a cada rodada no CI.
- **Configuração por variáveis de ambiente**, sem credenciais no código. E-mail e Slack operam em modo simulado quando não há credenciais.
- **Fontes por arquivo ou URL**: aceita CSV local ou planilha do Google publicada.
- **Painel** com tema Auto/Claro/Escuro, gráfico de rosca, filtros por severidade e código Python destacado linha a linha. Funciona por duplo clique (dados embutidos) e online pelo GitHub Pages.
- **Execução diária automática** pelo GitHub Actions, que também publica o resultado atualizado no painel.

## Estrutura
```
├── src/
│   ├── gerar_dados.py          # cria dados fictícios reprodutíveis (seed fixa)
│   └── conciliacao.py          # pipeline: leitura → conciliação → entrega
├── tests/test_conciliacao.py   # testes das regras de negócio
├── data/                       # erp.csv · extrato.csv · ajustes.csv · planilha_financeira.xlsx
├── docs/                       # painel (index.html), resultado.json e demo.gif
└── .github/workflows/          # execução diária + testes
```

## Rodando na sua máquina
Pré-requisito: Python 3.10+.
```bash
git clone https://github.com/diegomichelsen/contabilidade.git
cd contabilidade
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
Para dados reais, prefira uma API autenticada, e não publicação pública.

## Configuração
| Variável | Para quê | Padrão |
|---|---|---|
| `FONTE_ERP` · `FONTE_EXTRATO` · `FONTE_AJUSTES` | caminho ou URL dos CSVs | `data/*.csv` |
| `TOLERANCIA_VALOR` · `TOLERANCIA_DIAS` | regras de casamento | `0.01` · `3` |
| `SMTP_HOST` `SMTP_USUARIO` `SMTP_SENHA` `EMAIL_DESTINATARIOS` | envio real de e-mail | simulado |
| `SLACK_WEBHOOK_URL` (secret no GitHub) | alerta real no Slack | simulado |

## Publicação (GitHub Pages + Actions)
1. **Settings → Pages**: Branch `main`, pasta `/docs`.
2. **Settings → Actions → General → Workflow permissions**: Read and write.
3. **Actions → Conciliação diária → Run workflow** para testar. Depois roda sozinho todo dia às 08:00 (Brasília).

## Roadmap
- [ ] Leitura de OFX/CNAB e APIs bancárias
- [ ] Múltiplas contas e moedas
- [ ] Banco de dados para histórico
- [ ] Aprovação de justificativas pelo painel

## Autor
**Diego Michelsen**. Projeto de portfólio sobre automação de processos financeiros com Python.
