# 095 - Core candidate v15: code guards for the failures of the v9 run

Owner reply "faz" on 2026-12-28: fix the six errors of phase 094 in code, on this machine, with tests, without any model call. A new paid run needs its own go.

In 221 saved development answers, the wrong currency occurred twice, a leaked instruction once and the wrong noun once.

With records only:

1. A legal threat, or a refund above what the agent may approve, goes to a human even when the classifier does not say so.
2. An answer that repeats a sentence of its own instructions never reaches the customer: the ticket goes to a human. This contains the error; it does not make the answer good.
3. An amount of a record keeps the currency of the record.
4. A missing invoice is called an invoice, and a missing order an order.
5. A customer who reports what came in the box (another, missing or broken item) and whose ticket was classified `other` is treated as `shipping`, so the order number is asked. A question about a policy is not touched.
6. When a code, link or message never arrives, the agent does not ask for an error message; it asks if the registered phone or e-mail is right and what was tried.

Criteria, written before the code and the probes:

- Escalation rule: on all earlier development tickets and probes, 0 tickets that should be answered are escalated.
- Probes: 48 new phrases, written after the rules are committed and checked once: 12 to escalate and 12 near-misses, 6 box problems and 6 near-misses, 6 messages that never arrive and 6 near-misses. Pass: at least 10 of 12 escalations, 0 of 12 near-misses escalated, at least 5 of 6 and at most 1 of 6 wrong in each of the other two groups.
- The first result is recorded even if a rule is changed later.
- Prompts, grader v6, closed campaigns and the holdout do not change.

The effect on whole answers stays PENDING until a run. The probes come from the same author as the rules.

## Revision after the first probe check

The first check failed: 7 of 12 escalations and 4 of 6 messages found, 5 of 6 box problems, no false alarm in any group (`probes-first.txt`). One revision widens the word groups. It is checked once on 48 other new phrases, written after the revision is committed, with the same lines. No third round: whatever that check gives is the result, and the first set then only guards against regressions.
