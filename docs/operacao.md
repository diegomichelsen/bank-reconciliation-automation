# Operação: instalar, configurar e publicar

[← Voltar ao README](../README.md)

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
