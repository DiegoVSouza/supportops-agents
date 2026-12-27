# Tool contract: synthetic records (`search_knowledge`, `lookup_billing`)

**Status: ACTIVE for synthetic evaluation only.** Real sources stay as proposals in the other files of this folder.

| | |
|---|---|
| Code | `src/supportops_agents/records.py`, class `SyntheticRecords` |
| Source | one versioned JSON file with `synthetic: true`; development uses `evals/datasets/records-dev-v1/records.json` |
| Called by | the Core runner, once before `kb_researcher` and once before `billing_agent`; the model cannot call it or pass arguments |
| Input | ticket text (untrusted: it can only name a reference), the category from the classifier, the customer from the trusted ticket context |
| Output | plain text up to 200 UTF-8 bytes: the records, or the reason for having none |

- `lookup_billing`: invoices named in the text that belong to the customer; for a billing ticket that names none, the two latest invoices of the customer.
- `search_knowledge`: the same for orders (one, shipping tickets); otherwise the policy with the best title match, at least two different words.
- Reasons: `<number>: not found in this account`, `no invoice number given`, `no order number given`, `no matching policy`, `no invoice lookup` (not a billing ticket). They describe the lookup and never tell the model what to answer.
- A record of another customer gives the same answer as a missing one. Without a customer only policies can be found.
- Read-only: no write, network, payment, message or cancellation method exists. The file is read once.
- The records hold no expected answer, rubric or instruction to the model. Expectations are in `cases.jsonl`, which never reaches a prompt.
- A file with other fields, without `synthetic: true`, or a result over the bound raises `RecordsError`.

## Next step

`next_step(category, summary, evidence, ticket)` turns the two lookup results into one instruction for the responder. Order: contradiction, endless-request flag, record found, number not found, then what to ask for each category. A named invoice or order decides the category. A refund asked for without any transaction is a contradiction, and so is cancelling an order next to an explicit request to deliver it; the model's contradiction flag is ignored when the ticket only asks questions. For a charge, the problem is asked only when the ticket is unclear about it; for sign-in and technical problems, only what the ticket does not say yet (error message, device or app, what was tried). The code also names the reply language, English or Brazilian Portuguese, from the words of the ticket. It adds no ticket-specific text and reads no expectation.
