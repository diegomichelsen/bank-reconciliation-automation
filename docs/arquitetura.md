# Arquitetura

[← Voltar ao README](../README.md)

## Visão geral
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

## Estrutura do repositório
```
├── src/
│   ├── gerar_dados.py          # dados fictícios reprodutíveis (seed fixa)
│   └── conciliacao.py          # pipeline: leitura → conciliação → entrega
├── tests/test_conciliacao.py   # testes das regras de negócio
├── data/                       # erp.csv · extrato.csv · ajustes.csv · planilha_financeira.xlsx
├── docs/                       # painel (index.html), resultado.json e demo.gif
└── .github/workflows/          # execução diária, testes e release
```

## Qualidade e confiabilidade
- **10 testes automatizados** (`pytest`) cobrindo conciliação exata, aproximação, valor e data divergentes, duplicidade, ausências nos dois lados e reutilização de lançamento.
- **CI:** os testes rodam em cada push e pull request e antes de cada execução agendada. Se falharem, a conciliação não roda.
- **Validação de entrada:** colunas obrigatórias e linhas inválidas são tratadas e registradas no log.
- **Reprodutibilidade:** dados de demonstração gerados com seed fixa (`src/gerar_dados.py`).
- **Segurança básica:** nenhuma credencial no código; tudo por variável de ambiente ou *secret* do GitHub.
- **Degradação segura:** sem credenciais, e-mail e Slack operam em modo simulado e o job não falha.
