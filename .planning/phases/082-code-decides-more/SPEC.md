# 082 - Code decides more (Core candidate v12)

Owner reply "faz" on 2026-12-27 to: "Posso fazer essas duas mudanças, só no seu computador e sem chamar o modelo?" No provider call, new campaign or call cap in this phase.

Across `p01-records-dev-v3` to `-v6` (61 good of 83 answered) wording changes brought no clear gain. Most errors came from a decision of the model that the code can make. Requirements, each a general rule:
1. A named invoice or order decides the category.
2. A contradiction flag is ignored when the ticket only asks questions. A refund asked for without any transaction is always a contradiction.
3. The classifier no longer flags vague charges. The code asks what is wrong only when the ticket is unclear about it.
4. For sign-in and technical problems the code asks at most two things the ticket does not say: error message, device or app, what was tried.
5. Records label the invoice date (`dated`) and the receiver (`received by`).
6. The step for a missing policy no longer says "subject", a word the model copied from the internal ticket.
