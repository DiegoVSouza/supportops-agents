# 085 - Contradictions found by code (Core candidate v13)

Owner reply "faz" on 2026-12-27 to: "Posso corrigir a detecção de pedidos contraditórios no código do P01, só no seu computador e sem chamar o modelo?" No provider call. The sealed holdout is not opened.

1. The code finds an order that is cancelled and explicitly delivered in the same ticket, and more ways of asking a refund without a transaction.
2. A similar ticket that holds no contradiction is never flagged by the code. Precision comes first: a false conflict spoils an answer that would be right.
3. Everything else stays with the flag of the model.
4. Test phrases are written before the rule they test, and each first result is kept.
