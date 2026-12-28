# P01 — Orquestração multiagente

<!-- case:start -->
## O case

- **Problema.** Triagem multiagente precisa de um laço limitado, e demos de framework raramente comparam em um mesmo contrato.
- **Decisão.** Um supervisor delega a workers especialistas com estado compartilhado e limite rígido de passos. Cada adaptador de framework fica atrás de um contrato `TriageRunner`, então a escolha é medida.
- **Medido.** 294 testes offline passam (`LLM_MODE=fake`). Com modelo real (`gpt-oss-20b`) e pedidos sintéticos: uma pergunta separada achou 30 de 32 contradições, contra 9 de 32 quando o classificador tinha que perceber sozinho. A última rodada do agente completo teve 18 de 24 respostas boas, e a meta era 20. **A qualidade não está aprovada.**
- **Como rodar.** `uv sync --locked --all-groups && uv run --locked python scripts/check_fast.py`
- **Limites.** O agente não percebe com segurança quando uma pessoa precisa assumir (ameaça, fraude, reembolso acima do limite). Esses pedidos precisam de revisão humana. O teste final lacrado nunca foi rodado.
- **Docs.** [Arquitetura](docs/architecture.md), [decisões](docs/decisions).
<!-- case:end -->

Este projeto trata tickets de SupportOps com um supervisor determinístico e o contrato comum `TriageRunner`. `Ticket` e `TriageDecision` continuam doubles locais do P01. O wheel P00 1.0.1 é instalado isoladamente para exportar o conjunto dourado; versão, commit de origem, SHA-256 e comando consumidor ficam em `docs/harness/sources.lock.json`. O padrão é `LLM_MODE=fake`, sem chamar provedores. Só o runner Core foi medido com modelo real, em rodadas de uso único autorizadas uma a uma pelo dono.

## Arquitetura

O fluxo classifica o ticket, busca contexto, verifica cobrança e prepara a resposta. Ele termina com aprovação, escalonamento ou limite de passos. Os seis runners funcionam em fake mode; LangGraph também cobre paralelismo, retries, checkpoint SQLite e pausa para aprovação humana. Os diagramas e detalhes ficam no [README.md](README.md).

## Como executar

```powershell
uv sync --group frameworks
uv run --group frameworks python scripts/check_fast.py
$env:PYTHONPATH = "src"
uv run --group frameworks python -m supportops_agents.demo
uv run --group frameworks python -m supportops_agents.comparison --output artifacts/runs/latest
```

O check completo executa testes unitários, comparação sintética, demonstração local e checagens estruturais:

```powershell
uv run --group frameworks python scripts/check_full.py
```

Cada validação grava comando, código de saída e saída em `artifacts/evidence/`.

## Resultados e limitações

### Rodadas com modelo real (runner Core)

Pedidos sintéticos em português e inglês, uma tentativa em cada, `openai/gpt-oss-20b`. Cada rodada usou pedidos novos: são medições separadas, não uma evolução. As notas são de um revisor de IA às cegas (Claude Opus 5.6), não de uma pessoa.

| Rodada | Versão | Respostas boas | Meta |
|---|---|---|---|
| `p01-records-dev-v7` | v12 | 20 de 24 | 20, batida |
| `p01-records-dev-v8` | v13 | 21 de 24 | 20, batida |
| `p01-records-dev-v9` | v14 | 18 de 24 | 20, **não batida** |

**O que funcionou:** perguntar sobre contradição em uma chamada separada, com espaço para o modelo raciocinar.

| As mesmas 64 frases novas, 32 com contradição | Achadas | Alarmes falsos |
|---|---|---|
| Classificador, uma pergunta para tudo | 9 de 32 | 5 de 32 |
| Pergunta separada, mesmo modelo | 30 de 32 | 1 de 32 |
| Pergunta separada, `gpt-oss-120b` | 32 de 32 | 0 de 32 |

**O que não funcionou:** perceber quando uma pessoa precisa assumir. Regras de palavras acharam 7 e depois 6 de 12 frases novas. Incluir essa resposta na pergunta separada perdeu 6 de 14, antes de a rodada parar por recusas do provedor.

O código atual (v15) tem a pergunta separada, usada só nas rodadas que a ligam, e proteções contra instrução vazada, moeda trocada e ameaças. O efeito das proteções nas respostas completas está `PENDING`. Existe um teste final de 42 casos lacrados que nunca foi rodado: um caso crítico errado já reprova, e a fraqueza que ficou é justamente em casos críticos.

### Comparação entre frameworks

O resultado fake cobre fluxo de controle, não qualidade de modelo. Os seis runners passam os contratos sintéticos. A comparação de qualidade entre eles continua `PENDING`.

Toda chamada real passa por uma fronteira contabilizada: autorização do dono em commit, manifesto congelado, pior custo reservado antes da chamada e nenhuma repetição. O limite é de quatro workers e, quando ligada, mais a pergunta separada. Os frameworks ficam restritos a fake/replay, com telemetria desabilitada antes da importação. Não há executor de ferramentas externas ou efeitos financeiros no Core atual.

Os contratos `Ticket` e `TriageDecision` são doubles locais e não importam código de repositórios irmãos. O relatório exercita os 60 casos do wheel P00 instalado, mas os campos de decisão sem equivalente no contrato P01 são marcados caso a caso. O uso do wheel junto com CrewAI no mesmo ambiente está bloqueado pelas versões incompatíveis de Pydantic; o exportador roda isoladamente. Consulte [ADR-001](docs/decisions/ADR-001-framework-scope.md) para a decisão sobre os frameworks Microsoft.

## Resposta de entrevista

**PT:** Como evitar que um supervisor multiagente entre em loop? Cada chamada conta como passo, o limite é validado como inteiro positivo e a execução só termina quando há resposta aprovada, escalonamento ou limite atingido. O teste usa um fake que nunca aprova.

**EN:** How do you prevent a multi-agent supervisor from looping forever? Every worker call counts as a step, the limit must be a positive integer, and execution stops on approval, escalation, or the limit. A fake that never approves covers the boundary.
