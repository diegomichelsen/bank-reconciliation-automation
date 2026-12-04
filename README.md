# 🏦 Conciliação Bancária Automatizada (Python + Painel)

Automação que concilia **lançamentos do ERP × extrato bancário**, aponta divergências, gera relatório em Excel, simula/envia e-mail e alerta no Slack, e publica o resultado num **painel visual** (HTML) onde você clica em ▶ e assiste o processo rodar.

> Dados 100% fictícios. Projeto de portfólio: troque as fontes por dados reais e ele vira rotina de produção.

## O problema que resolve
Muitas empresas ainda conferem extrato × ERP **à mão, em planilhas**: horas por dia, risco de erro, divergências descobertas tarde. Aqui o processo roda sozinho todo dia, com regras claras, testes e rastreabilidade.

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

**Regras de negócio**

| Resultado | Quando acontece |
|---|---|
| Conciliado | mesmo documento, mesmo valor (tolerância R$ 0,01), data dentro de 3 dias |
| Conciliado (aproximação) | banco sem nº de documento; casa por valor idêntico + data próxima |
| Valor divergente | mesmo documento, valores diferentes |
| Data divergente | mesmo documento e valor, mas datas distantes demais |
| Duplicado no ERP | mesmo documento + valor lançado duas vezes |
| Ausente no extrato | existe no ERP, banco não tem (ex.: pagamento não compensado) |
| Ausente no ERP | existe no banco, ERP não tem (ex.: tarifas, IOF) |

Divergências com justificativa em `ajustes.csv` (aprovadas pela tesouraria) aparecem como **justificadas** e não contam como pendentes. Severidade (alta/média/baixa) e valor em risco são calculados automaticamente.

## Estrutura
```
├── src/
│   ├── gerar_dados.py      # cria dados fictícios reprodutíveis (seed fixa)
│   └── conciliacao.py      # pipeline completo (leitura → conciliação → entrega)
├── tests/test_conciliacao.py   # 7 testes das regras de negócio
├── data/                   # erp.csv · extrato.csv · ajustes.csv · planilha_financeira.xlsx
├── docs/                   # painel (index.html) + resultado.json  ← GitHub Pages
└── .github/workflows/      # execução diária automática + testes
```

## Rodando na sua máquina
Pré-requisito: Python 3.10+.
```bash
git clone https://github.com/diegomichelsen/conciliacao-financeira.git
cd conciliacao-financeira
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m src.gerar_dados          # (opcional) regera os dados fictícios
python -m src.conciliacao          # roda a automação
python -m pytest -q                # roda os testes (pip install pytest)
```
Depois, abra `docs/index.html` (duplo clique) e clique em **▶ Executar**. Para servir como site local: `cd docs && python -m http.server 8000` → http://localhost:8000.

## Usando o Google Planilhas
1. Acesse sheets.google.com → **Arquivo → Importar → Upload** → `data/planilha_financeira.xlsx` (abas ERP, Extrato, Ajustes).
2. Para o Python ler direto da planilha: em cada aba, **Arquivo → Compartilhar → Publicar na Web → CSV**. Copie os 3 links e defina:
```bash
export FONTE_ERP="https://docs.google.com/.../pub?gid=0&output=csv"
export FONTE_EXTRATO="https://docs.google.com/.../pub?gid=123&output=csv"
export FONTE_AJUSTES="https://docs.google.com/.../pub?gid=456&output=csv"
```
Pronto: o time financeiro edita a planilha e o script lê a versão mais nova. (Para dados reais, prefira API autenticada, não publicação pública.)

## Publicando no GitHub (painel online + execução diária)
1. Crie o repositório e suba tudo: `git init && git add . && git commit -m "feat: conciliação automatizada" && git branch -M main && git remote add origin <URL> && git push -u origin main`
2. **Settings → Pages → Branch: main, pasta /docs** → o painel fica em `https://SEU-USUARIO.github.io/conciliacao-financeira/`.
3. **Settings → Actions → General → Workflow permissions → Read and write**.
4. Aba **Actions → Conciliação diária → Run workflow** para testar. Ele roda sozinho todo dia às 08:00 (Brasília), executa testes, concilia e atualiza o painel.

## Configuração (variáveis de ambiente)
| Variável | Para quê | Padrão |
|---|---|---|
| `FONTE_ERP` / `FONTE_EXTRATO` / `FONTE_AJUSTES` | caminho ou URL dos CSVs | `data/*.csv` |
| `TOLERANCIA_VALOR` · `TOLERANCIA_DIAS` | regras de casamento | `0.01` · `3` |
| `SMTP_HOST` `SMTP_USUARIO` `SMTP_SENHA` `EMAIL_DESTINATARIOS` | envio real de e-mail | simulado |
| `SLACK_WEBHOOK_URL` (secret no GitHub) | alerta real no Slack | simulado |

## Como apresentar a uma empresa
- **Dor:** "quantas horas por dia o time gasta conferindo extrato?"
- **Solução:** regras explícitas, execução diária, justificativas rastreáveis, alerta só do que importa.
- **Prova:** painel ao vivo + testes + log de execução. **Próximos passos:** integração com ERP/banco via API, múltiplas contas, aprovação de ajustes no painel.

## Roadmap
- [ ] Leitura de OFX/CNAB e APIs bancárias · [ ] Múltiplas contas e moedas · [ ] Banco de dados para histórico · [ ] Aprovação de justificativas pelo painel
