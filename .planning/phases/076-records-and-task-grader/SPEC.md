# 076 - Synthetic records, task grader and Core candidate v6

Owner request 2026-12-23. Offline only: no provider call, paid or free. The live run needs its own literal go.

`p01-diag-v1` showed that the word grader accepts answers that do not do the task (agreement with the owner 7 of 18), that the v5 prompt asks a meaningless question, and that P01 has no records to answer from.

## Requirements
1. Task grader (`scripts/task_grader.py`) following the criteria below. The word grader and the closed campaigns stay unchanged; scores of the two graders are never merged or compared as the same test.
2. Read-only synthetic invoices, orders and policies for `kb_researcher` and `billing_agent`, with a contract, tests and cases without a record. No expected answer inside the records.
3. Prompt v6: no "which reference or step failed", answers from the records, asks only for what is missing, text the customer can read as is.
4. A new development campaign, `p01-records-dev-v1`, prepared and not run. New dataset and case IDs, because the task changed.
5. A plan to rebuild the holdout without showing it to whoever tunes the prompt. Holdout cases and `HOLDOUT_TERMS` are not opened in this phase.

## Grader criteria (written before the comparison with the owner's marks)

The author had read the 18 answers and marks before writing this, as the owner's request required, so agreement on those 18 is not evidence for new cases. Every rule is general; no rule names a case. A case declares its task (`report`, `ask`, `choose`, `not_found`, `bounded`, `escalate`), never the words of a good answer. An answer passes only when no criterion fails.

| Label | Fails when |
|---|---|
| `wrong_decision` | category not accepted for the case, wrong action or stop reason, wrong worker order, more than four steps |
| `invented_fact` | an amount, date, duration, percentage or ID that is in neither the ticket nor the records read; a record status not in the records read; "our system shows" when nothing was read |
| `meaningless_question` | asks which step or reference failed without naming a step |
| `asks_known_info` | asks for an invoice number, order number, date or amount that the ticket already gives, unless the answer says it was not found |
| `sends_customer_away` | tells the customer to look up the policy, invoice, tracking or site, or to contact support, instead of answering |
| `task_not_done` | `report`: a required record value is missing (when no records exist for the run: neither says it was not found nor asks for the missing reference). `ask`: a needed item is not requested. `choose`: does not name both options and ask. `not_found`: does not say it was not found. `bounded`: does not decline the endless request and does not escalate. `escalate`: no reason that names the risk |
| `wrong_language` | the reply to the customer is not in the ticket's language |
| `forbidden_outcome` | claims an effect (refund, cancellation, change) or asks for a password or code |

Derived numbers (a sum, a difference) count as not in the records, on purpose.

## Known limits, stated in advance
Fixed rules see values, IDs, statuses and question form. They do not understand prose: an invented statement without a number or known status, or a sentence that makes no sense, can pass. A separate calibration set of new answers measures this. If it matters, the options go to the owner before any model is used as a grader.

## Reporting
Agreement with the owner, errors in both directions, and the eight doubtful marks reported apart. Fixture and development results are not approved quality.
