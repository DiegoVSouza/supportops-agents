# Orquestração multiagente — conhecimento do P01

## Padrões

- **Supervisor-worker:** um supervisor escolhe o próximo worker e mantém o contrato de parada. É útil quando existe uma sequência de decisões com uma política central de encerramento. O núcleo deste projeto demonstra esse padrão.
- **Handoff:** um worker transfere o controle para outro agente ou para um humano. Registre o destino, o motivo e os dados mínimos necessários no estado compartilhado.
- **Planner-executor:** um componente formula etapas e outro executa. O plano precisa de limite e validação; caso contrário, o planejador pode aumentar o trabalho sem critério de fim.
- **Paralelismo:** tarefas independentes, como consulta à base de conhecimento e conferência de cobrança, podem rodar em paralelo. Só una resultados quando ambos terminarem, e trate falhas parciais.
- **HITL:** uma ação que exige autoridade humana pausa a execução, persiste o estado e retoma com uma decisão validada. Uma mensagem no prompt não substitui autorização real.

## Estado e falhas típicas

O estado compartilhado guarda ticket, classificação, contexto de KB, conferência de cobrança e resposta. Registros de passos explicam a sequência. Não duplique o estado em uma segunda memória sem definir qual cópia é canônica.

Loops surgem quando nenhum critério explícito encerra a execução ou quando revisões podem se repetir sem limite. Estado inconsistente aparece quando dois ramos escrevem no mesmo campo sem política de merge. Outros casos comuns são resposta sem evidência da KB, escalonamento perdido e retry que duplica efeito externo. Os testes atuais cobrem limite, aprovação, escalonamento, saída malformada, retry transitório LangGraph e retomada do checkpoint em um segundo processo.

## Quando escolher cada framework

- **Core Python:** fluxo curto, previsível e com poucas dependências.
- **LangGraph:** grafo com ramificações, retries por nó, checkpoint e interrupções humanas; este projeto implementa e testa esses comportamentos.
- **CrewAI:** equipes de agentes orientadas a papéis e tarefas, com Flow quando se quer controle estruturado.
- **AutoGen clássico:** estudo de compatibilidade com conversas multiagente clássicas; para investimento atual, avalie Microsoft Agent Framework separadamente.
- **Semantic Kernel clássico:** compatibilidade com aplicações que usam Kernel e plugins; não confundir com o sucessor Microsoft Agent Framework.
- **LlamaIndex Workflows:** aplicações cuja orquestração acompanha ingestão, retrieval e componentes de dados. As páginas oficiais recomendam Workflows para novos fluxos, em vez de QueryPipeline.

Esses cenários são orientação de arquitetura, não resultados de benchmark deste projeto. Os cinco adapters de framework executam os 60 casos P00 em modo fake; os resultados indicam os campos e as distinções de ação sem equivalente no contrato P01. O fixture veio do wheel instalado P00 1.0.1, com commit e SHA-256 registrados. A qualidade dos frameworks com modelo real não foi avaliada; só o Core foi (veja abaixo).

## O que as rodadas com modelo real ensinaram

- **Uma pergunta por vez.** O classificador respondia categoria, resumo, risco e contradição em 256 tokens e achou 9 de 32 contradições. Uma chamada só para isso, com exemplos e mais raciocínio, achou 30 de 32 com o mesmo modelo. Mudaram várias coisas juntas, então o ganho é do pacote.
- **Juntar outra pergunta não funcionou.** Ao pedir também "precisa de uma pessoa?", a rodada perdeu 6 de 14 e parou por recusas do provedor.
- **Lista de palavras não generaliza.** Acertava as frases que eu já tinha visto e achou 7 e depois 6 de 12 em frases novas. Serve de rede de segurança, não de solução.
- **Critério antes do dado.** Meta, frases e pergunta entraram em commit antes de cada rodada. Por isso dá para dizer que a v14 não bateu a meta (18 de 24, meta 20) sem discussão.
- **O corretor também erra.** O corretor em código e o revisor de IA concordaram em 17 de 24 na última rodada.

**PT:** Quando você separa uma tarefa em outra chamada? Quando ela falha dentro de um prompt que já faz muita coisa e o erro custa caro. Eu medi: 9 de 32 dentro do classificador, 30 de 32 em uma chamada própria, com o mesmo modelo. O custo é uma chamada a mais por pedido.

**EN:** When do you split a task into its own model call? When it fails inside a prompt that already does several things and the mistake is expensive. I measured it: 9 of 32 inside the classifier, 30 of 32 in its own call, same model. The price is one more call per ticket.

**PT:** O agente está pronto? Não. A última rodada ficou abaixo da meta, e ele ainda deixa passar pedidos que precisam de uma pessoa. Por isso não rodei o teste final e deixei essa fraqueza escrita.

**EN:** Is the agent ready? No. The last run was below its target, and it still misses tickets that need a person. So I did not run the final test, and I wrote that weakness down.

## Fontes oficiais consultadas

- LangGraph: [interrupções](https://langchain-ai.github.io/langgraph/concepts/breakpoints/) e [checkpoints](https://langchain-ai.github.io/langgraph/reference/checkpoints/).
- CrewAI: [conceitos de agentes e flows](https://docs.crewai.com/core-concepts/Agents).
- Microsoft: [Agent Framework 1.0](https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/), [migração AutoGen](https://learn.microsoft.com/agent-framework/migration-guide/from-autogen), [migração Semantic Kernel](https://learn.microsoft.com/agent-framework/migration-guide/from-semantic-kernel).
- LlamaIndex: [Workflows](https://docs.llamaindex.ai/en/stable/module_guides/workflow/) e [QueryPipeline](https://docs.llamaindex.ai/en/stable/module_guides/querying/pipeline/).

## Resposta de entrevista

**PT:** Como evitar que um supervisor multiagente entre em loop? Cada chamada conta como passo, o limite é inteiro positivo e o fluxo termina por aprovação, escalonamento ou limite. Um teste com resposta fake que nunca aprova prova a condição de parada.

**EN:** How do you prevent a multi-agent supervisor from looping forever? Every worker call counts as a step, the limit is a positive integer, and the workflow ends on approval, escalation, or the limit. A fake response that never approves proves the stop condition.
