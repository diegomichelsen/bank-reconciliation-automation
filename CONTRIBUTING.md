# Como contribuir

Sugestões e correções são bem-vindas. Para mudanças grandes, abra antes uma [issue](https://github.com/diegomichelsen/bank-reconciliation-automation/issues) explicando o problema.

## Preparar o ambiente

Requer Python 3.10 ou mais recente.

```bash
git clone https://github.com/diegomichelsen/bank-reconciliation-automation.git
cd bank-reconciliation-automation
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

Nenhuma chave é necessária para rodar a demonstração e os testes.

## Antes de abrir o pull request

Rode os testes:

```bash
python -m pytest
```

- Crie uma branch a partir da `main`, por exemplo `feat/leitura-ofx` ou `fix/tolerancia-data`.
- Use [Conventional Commits](https://www.conventionalcommits.org/pt-br/): `feat:`, `fix:`, `docs:`, `test:`, `chore:`.
- Mudou comportamento? Inclua um teste.
- Registre a mudança em [CHANGELOG.md](CHANGELOG.md), na seção **Não lançado**.

## Arquivos gerados

Não edite à mão; altere o gerador e rode de novo:

| Arquivo | Gerado por |
|---|---|
| `docs/resultado.json` e os dados de `docs/index.html` | `python -m src.conciliacao` |
| `requirements*.txt` | `uv pip compile` (abaixo) |

## Atualizar dependências

As dependências diretas ficam nos arquivos `.in`; os `.txt` guardam as versões exatas. Com o [uv](https://docs.astral.sh/uv/) instalado:

```bash
uv pip compile --universal --python-version 3.10 --upgrade requirements.in -o requirements.txt
uv pip compile --universal --python-version 3.10 --upgrade requirements-dev.in -o requirements-dev.txt
```

## Segurança e dados

Nunca envie chaves, o arquivo `.env` ou dados reais de clientes. Todos os dados do projeto são fictícios.
