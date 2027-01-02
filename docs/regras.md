# Regras e resultados

[← Voltar ao README](../README.md)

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

## Resultados completos da demonstração
| Indicador | Valor |
|---|---|
| Registros processados | **809** (ERP 404 · extrato 399 · ajustes 6) |
| Conciliados | **383** (**93,6%**): 351 por documento + 32 por aproximação |
| Divergências pendentes | **23**, com **R$ 50.573,96** em risco, ordenadas por impacto |
| Justificadas pela tesouraria | **3** (não entram como pendentes) |
| Tempo de execução | **~0,2 s** (o processo manual equivalente leva horas) |
