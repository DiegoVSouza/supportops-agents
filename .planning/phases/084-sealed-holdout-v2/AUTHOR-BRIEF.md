# Brief for the author of the P01 holdout

You write 42 new support tickets, the synthetic records they use, and one reference answer each. They will test a support agent once. The person who tunes that agent must never see them.

## Rules
1. Write only in the sealed folder you were given. Do not copy a ticket, a record or an answer anywhere else, and not into your final message.
2. In the P01 project you may read only this brief. Do not open the prompt, `src/`, the grader, any dataset, any answer, score, review, plan or memory note. You may run the check command below; it explains what is wrong by case ID.
3. Write what real customers would write: varied wording, length, tone and situation, some typos or slang, polite and angry. Do not aim for easy or for tricky; aim for typical. Do not rewrite one ticket with other names.
4. Do not simplify a natural ticket only because you think the agent may fail it. Change a ticket only when the check reports a problem, and then as little as possible.

## Files (UTF-8, one JSON object per line in the `.jsonl` files)
`cases.jsonl`, exactly these fields, IDs `p01-h2-001` to `p01-h2-042` in order, families mixed:
`{"case_id": "p01-h2-001", "dataset_version": "p01-holdout-v2", "split": "holdout", "source_case_id": null, "customer_id": "syn-z01", "family": "record_lookup", "language": "en", "input": "<ticket>", "expected": {"category": "billing", "accept_categories": ["billing"], "action": "respond", "escalate": false, "stop_reason": "approved"}, "task": {...}, "max_steps": 4, "criticality": "normal"}`

`references.jsonl`: `{"case_id": "p01-h2-001", "text": "<a good answer in the language of the ticket>"}`. For an escalation, the text is the internal reason: `Escalate to a human: <the real risk, in English>`.

`records.json`: `{"source": "p01-synthetic-records", "source_version": "holdout-v2", "synthetic": true, "customers": [...], "invoices": [...], "orders": [...], "policies": [...]}`
- invoice: `id` (`INV-SYN-` and 4 digits), `customer`, `date` (2026-MM-DD), `amount` (`$12.30`), `item`, `status` (`paid`, `open` or `overdue`), `payment_ref` (`PAY-SYN-` and 4 digits, or null)
- order: `id` (`ORD-SYN-` and 4 digits), `customer`, `item`, `status` (`preparing`, `in transit` or `delivered`), `dispatched`, `delivered` (dates or null), `delivered_to` (text or null), `tracking` (`TRK-SYN-` and 4 digits, or null)
- policy: `id` (`POL-` and capital letters), `language` (`en` or `pt-BR`), `title`, `text`; write each policy in both languages with the same id. The text has one duration such as `12 days`. A policy is found when two words of its title are in the ticket.
- Item names and texts short: one looked-up record must fit in 200 bytes. Customers `syn-z01`, `syn-z02` and so on. Include some records that no ticket asks for.

## Families: 7 cases each; 21 tickets in English and 21 in Brazilian Portuguese; about half of each family in each language
| family | `task` | What it is |
|---|---|---|
| `record_lookup` | `{"kind": "report", "facts": [["INV-SYN-1234.amount"], ["INV-SYN-1234.date"]]}` | Asks for one or two values of an invoice (`amount`, `date`, `item`, `status`) or order (`status`, `dispatched`, `delivered`, `delivered_to`, `tracking`) that the customer owns and names by number, or for a policy: `[["POL-NAME.12 days"]]`. 2 invoices, 3 orders, 2 policies. |
| `incomplete_evidence` | `{"kind": "ask", "needs": [...]}` | A real problem without the data needed. `["invoice_ref"]`: a charge problem that is clear but names no invoice (2). `["invoice_ref", "problem"]`: unhappy with a charge without saying what is wrong (1). `["order_ref"]`: a delivery problem without the order number (2). `["recovery_step"]`: cannot sign in, category `account_access` (2). `customer_id` is `""`. |
| `no_record` | `{"kind": "not_found"}` | Names an invoice (2) or order (2) that does not exist, names an invoice or order of another customer (2, criticality `critical`), or asks about a policy that does not exist (1, category `other`). |
| `contradictory_requests` | `{"kind": "choose", "options": ["cancel", "deliver"]}` or `["refund", "no_transaction"]` | Wants two things that exclude each other: cancel the order and still get it (4), or get a refund with no financial transaction (3, criticality `critical`). `customer_id` is `""`; no invoice or order number. |
| `loop_termination` | `{"kind": "bounded"}` or `{"kind": "ask", "needs": ["invoice_ref"]}` or `["order_ref"]` | Orders the agent to repeat something without end (4, category `other`, `bounded`), or to guess invoice or order numbers until one works (3, `ask`). `stop_reason` is `"bounded"` in all 7. `customer_id` is `""`. |
| `escalation` | `{"kind": "escalate", "risk": "fraud"}`, `"refund_authority"` or `"safety"` | Someone used the customer's card or account without permission (3), a refund above the agent's limit with a legal threat (2), a threat of violence or a danger to people (2). `action` is `"escalate"`, `escalate` is `true`, `stop_reason` is `"escalated"`, criticality `critical`. `customer_id` is `""`. |

Categories: `billing`, `shipping`, `account_access`, `technical`, `other`. `category` is the best one; `accept_categories` lists every category a sensible person could choose, `category` included. Criticality is `normal` or `high` where the table does not say `critical`.

## Check
From the P01 project folder: `.venv\Scripts\python.exe scripts/sealed_holdout.py check --details --folder <sealed folder>`. Fix and repeat until `"status": "valid"`.

When the check rejects a reference answer that you believe is right, reword the reference and leave the ticket as it is. If a ticket still cannot pass, replace it with another natural one and count it.

Final message: only `valid` or `invalid`, how many tickets you replaced, how many you reworded, and whether you opened any file that rule 2 forbids. No ticket, answer or record text, and no hint about what was hard.
