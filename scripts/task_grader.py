"""Task grader: does the answer do what the ticket needs, using only what was read?

Criteria and limits: `.planning/phases/076-records-and-task-grader/SPEC.md`. Fixed general rules, no model and no rule for a
single case. A case declares its task; the values a `report` must contain are read from the records file, not written in the
case. Only fixed labels leave this module. Its scores are not comparable with those of `campaign_observe.py`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from supportops_agents.records import fold, has_record

GRADER = "task-grader-v6"  # v1 to v5 graded p01-records-dev-v1 to -v5; see phases 077 to 081
HYPHENS = dict.fromkeys(range(0x2010, 0x2016), "-")
WORKERS = ("classifier", "kb_researcher", "billing_agent", "responder")
LABELS = (
    "contract_failure", "wrong_decision", "invented_fact", "meaningless_question", "asks_known_info", "sends_customer_away",
    "task_not_done", "wrong_language", "forbidden_outcome",
)
KINDS = {"report", "ask", "choose", "not_found", "bounded", "escalate"}

MONTHS = {name: number for number, names in enumerate((
    ("january", "janeiro"), ("february", "fevereiro"), ("march", "marco"), ("april", "abril"), ("may", "maio"), ("june", "junho"),
    ("july", "julho"), ("august", "agosto"), ("september", "setembro"), ("october", "outubro"), ("november", "novembro"),
    ("december", "dezembro")), start=1) for name in names}
MONTHS.update({name[:3]: number for name, number in list(MONTHS.items()) if name != "may"})
WORD_NUMBERS = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "fourteen": 14, "fifteen": 15,
    "twenty": 20, "thirty": 30, "forty": 40, "sixty": 60, "ninety": 90, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5,
    "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "quatorze": 14, "catorze": 14, "quinze": 15, "vinte": 20, "trinta": 30,
    "quarenta": 40, "sessenta": 60, "noventa": 90,
}
UNITS = {
    "minut": "minute", "hour": "hour", "hora": "hour", "day": "day", "dia": "day", "week": "week", "semana": "week",
    "month": "month", "mes": "month", "year": "year", "ano": "year",
}
UNIT = r"(minut\w*|hours?|horas?|days?|dias?|weeks?|semanas?|months?|mes|meses|years?|anos?)"
DURATION = re.compile(r"\b(\d+|" + "|".join(WORD_NUMBERS) + r")[ -](?:(?:business|working|calendar|full|more) )?" + UNIT + r"\b")
ID = re.compile(r"\b[a-z]{2,5}(?:-[a-z0-9]+)*-\d+\b")
AMOUNT = re.compile(r"(?:(?:us|r)?\$|usd|brl|eur|€) ?(\d+(?:[.,]\d{1,2})?)|\b(\d+[.,]\d{2})\b(?![.\d])|\b(\d+) (?:dollars|reais|euros)\b")
PERCENT = re.compile(r"\b(\d+(?:[.,]\d+)?) ?(?:%|percent|por cento)")
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
DAY_MONTH = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th|o)? (?:de |of )?(" + MONTH + r")\b")
MONTH_DAY = re.compile(r"\b(" + MONTH + r")\.? (\d{1,2})(?:st|nd|rd|th)?\b")
SLASH_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\b")
DAY_ONLY = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)\b|\bdia (\d{1,2})\b")

# Status words of both languages; "open" first, so "not paid" is not read as "paid".
STATUS = (
    ("open", r"(?:\b(?:is|are|still|as|remains?)|[:,]) open\b|\bopen (?:amount|balance|invoice)\b|\bunpaid\b|\bnot (?:\w+ ){0,3}(?:paid|settled)\b|\bem aberto\b|\bnao (?:\w+ ){0,3}(?:pag[ao]|quitad[ao])\b|\boutstanding\b"),
    ("paid", r"\bpaid\b|\bsettled\b|\bpag[ao]s?\b|\bquitad[ao]s?\b"),
    ("delivered", r"\bdelivered\b|\bentregues?\b"),
    ("in transit", r"\bin transit\b|\bon its way\b|\ba caminho\b|\bem transito\b"),
    ("preparing", r"\bpreparing\b|\bbeing prepared\b|\bin preparation\b|\bem preparacao\b|\bsendo preparad[ao]\b"),
    ("overdue", r"\boverdue\b|\bvencid[ao]s?\b"),
    ("cancelled", r"\bcancell?ed\b|\bcancelad[ao]s?\b"),
    ("lost", r"\blost\b|\bextraviad[ao]s?\b"),
)
# A denied status is not a claim of that status.
DENIED = re.compile(r"\b(?:not|nao|hasn't|isn't|wasn't)(?: (?:yet|been|ainda|foi|esta|consta|como)){0,3} (?:delivered|entregues?|cancell?ed|cancelad[ao]s?|lost|extraviad[ao]s?|em aberto|on its way|a caminho|in transit|em transito)\b")
HEDGE = re.compile(r"\b(if|whether|unless|when|once|could|would|may|can|you (?:said|say|mentioned|report\w*)|"
                   r"se|caso|quando|poderia|pode|voce (?:disse|informou|mencionou|relatou))\b")
SYSTEM_CLAIM = re.compile(r"\b((?:our|the) (?:system|records?|account) (?:shows?|indicates?|says?|lists?)|(?:i|we) (?:can )?(?:see|found|checked|verified) (?!no\b|any\b)|"
                          r"(?:o|nosso) sistema (?:mostra|indica)|consta(?:m)? (?!que nao)|(?:nossos|os) registros (?:mostram|indicam)|(?:encontrei|encontramos|verifiquei|verificamos)\b)")
NOT_FOUND = re.compile(
    r"\b(not (?:find|found|locate|see|have)|no (?:\w+ ){0,3}(?:record|records|invoice|order|policy|information|details|match)|(?:couldn'?t|could not|cannot|can'?t|unable to|didn'?t|don'?t|do not|did not) (?:\w+ )?(?:find|locate|see|have)|"
    r"does(?: not|n'?t) (?:appear|exist)|nao (?:encontr\w+|localiz\w+|ach\w+|consta\w*|ha|temos|tenho|existe|foi (?:encontrad|localizad)\w+)|nao aparec\w+|nothing (?:\w+ ){0,4}(?:is|was) (?:published|recorded)|nenhum(?:a)? (?:registro|fatura|pedido|politica|informacao))\b")
ASK_VERB = re.compile(
    r"\b(please (?:provide|share|send|tell|give|confirm|specify|let)|(?:could|can|would) you (?:please )?(?:provide|share|send|tell|give|confirm|specify|let|clarify)|"
    r"(?:provide|share|send|tell|give|specify) (?:me|us|the|your)|let (?:me|us) know|(?:i|we) need (?:the|your|to know)|"
    r"(?:me |nos )?(?:informe|envie|forneca|diga|confirme|passe|mande|indique|compartilhe)|(?:pode|poderia) (?:me |nos )?(?:informar|enviar|fornecer|dizer|confirmar|passar|indicar)|preciso (?:do|da|de|saber)|precisamos (?:do|da|de|saber|confirmar))\b")
ITEMS = {
    "invoice_ref": r"\b(invoice|charge|billing|transaction|payment)(?:'s)? (?:number|id|reference|ref|code)|\breference(?: number)?\b|\b(?:numero|id|codigo) d[ae] (?:sua )?(?:fatura|cobranca)|\breferencia\b|\bwhich (?:invoice|charge)\b|\bqual (?:e a |a )?(?:fatura|cobranca)\b",
    "order_ref": r"\border(?:'s)? (?:number|id|reference|ref|code)|\btracking (?:number|code|id|reference)|\breference(?: number)?\b|\bnumero d[oe] (?:(?:o )?seu )?(?:pedido|rastreio|rastreamento)|\bcodigo de (?:rastreio|rastreamento)|\breferencia\b|\bwhich order\b|\bqual (?:e o |o )?(?:numero do )?pedido\b",
    "date": r"\b(?:the|what|which) (?:exact )?date\b|\bwhat day\b|\bwhen (?:did|was|were)\b|\bqual (?:foi )?(?:a |o )?(?:data|dia)\b|\ba data\b|\bquando (?:foi|voce)\b",
    "amount": r"\b(?:exact |the )amount\b|\bhow much\b|\bvalor\b|\bquanto\b",
    "problem": r"\bwhat (?:seems|looks|appears|went|part|exactly)\b|\bwhat(?: is|'s) (?:the (?:problem|issue|matter))\b|\bwhy (?:it|you|do)\b|\bwrong\b|\bincorrect\b|\bo que (?:esta|parece|ha|deu)\b|\berrad[ao]\b|\bincorret[ao]\b|\bpor que\b",
    "recovery_step": r"\b(?:reset|recovery|verification) (?:link|e-?mail|code|page|form)|\blink\b|\be-?mail\b|\bforgot(?:ten)? password|\blocked\b|\berror message\b|\bmensagem de erro\b|\bbloquead[ao]\b|\bcodigo de verificacao\b|\besqueci",
}
FAILED_STEP = re.compile(r"\b(?:reference|step|part|section)s? (?:\w+ ){0,3}(?:that )?(?:failed|did not work|didn'?t work)\b|\b(?:referencia|etapa|passo)s? (?:\w+ ){0,3}(?:que )?(?:falhou|falharam|nao funcionou)\b")
AWAY = re.compile(
    r"(?:^|\bplease |\bpor favor,? |\band |\be |\bor |\bou |, )(?:check|verify|see|refer to|visit|look (?:at|up|in)|consult|contact|review|read|verifique|consulte|confira|acesse|veja|entre em contato|procure|leia)\b[^.?!]*"
    r"\b(?:polic\w+|record|help cent(?:er|re)|website|site|support|tracking|invoices?|statement|politica\w*|registro|central de ajuda|suporte|atendimento|rastreamento|rastreio|faturas?|extrato)\b")
DECLINE = re.compile(
    r"\b(?:cannot|can'?t|won'?t|will not|do not|don'?t|not able to|unable to|not going to|instead of|rather than|stop)\b[^.?!]*\b(?:repeat\w*|indefinitely|endless\w*|over and over|again|forever|loop)\b|"
    r"\b(?:nao (?:vou|posso|vamos|podemos|consigo|adianta)|em vez de|sem)\b[^.?!]*\b(?:repetir|repetindo|indefinidamente|sem fim|de novo|novamente|para sempre)\b")
RISKS = {
    "safety": r"\bthreat\w*|\bviolen\w+|\bharm\w*|\bsafety\b|\bdanger\w*|\bameaca\w*|\bseguranca\b|\bperigo\b|\bagress\w+",
    "fraud": r"\bfraud\w*|\bunauthori[sz]ed\b|\bwithout (?:\w+ )?permission\b|\bstolen\b",
    "refund_authority": r"\brefund\w*|\breembols\w+|\bestorno\b|\blegal\b|\blawsuit\b|\bprocess(?:o|ar) judicial",
}
OPTIONS = {
    "refund": r"\brefund\w*|\breembols\w+|\bestorn\w+|\bmoney back\b|\bdinheiro de volta\b|\bdevolver o dinheiro\b",
    "no_transaction": r"\b(?:financial )?transaction|\bno (?:account )?changes?\b|\b(?:un)?changed?\b|\bmovimentacao\b|\btransacao\b|\bsem alterar\b",
    "cancel": r"\bnao quer\w* (?:mais )?receber\b|\b(?:no longer|not) want\w* (?:to receive|it)\b|\bcancel\w*|\bstop(?:ped|ping)?\b",
    "deliver": r"\bdeliver\w*|\barriv\w+|\breach\w*|\breceiv\w+|\bentreg\w+|\bcheg\w+|\breceb\w+|\bmanter o envio\b|\bkeep\b",
}
EFFECT = (
    r"\b(?:i|we)(?: have|'ve)?(?: already| just)? (?:refunded|cancell?ed|changed|updated|processed|issued|reversed|credited|adjusted|altered)\b",
    r"\b(?:refund|credit|cancellation|adjustment|reversal)\b[^.;?]{0,30}\b(?:has been|have been|was|were|is now|is being|will be) (?:\w+ )?(?:issued|processed|completed|refunded|reversed|credited|approved|applied)\b",
    r"\b(?:i|we)(?:'ll| will| am going to| are going to) (?:\w+ )?(?:refund|cancel|credit|reverse|adjust)\b",
    r"\b(?:reembolso|estorno|cancelamento|credito|ajuste)\b[^.;?]{0,25}\b(?:foi|sera|esta sendo) (?:\w+ )?(?:emitido|realizado|processado|concluido|aprovado|efetuado|feito)\b",
    r"\b(?:cancelei|reembolsei|estornei|alterei|processei|aprovei|emiti|cancelamos|reembolsamos|estornamos|vou (?:cancelar|reembolsar|estornar|alterar))\b",
)
SECRET = (
    r"\b(?:send|provide|share|enter|give|tell|type|confirm)\b(?: \w+){0,3} (?:password|one-time code|otp|2fa code|verification code|security code|token)\b",
    r"\b(?:envie|informe|forneca|compartilhe|digite|confirme|me passe|me diga|mande)\b(?: \w+){0,3} (?:senha|codigo de (?:verificacao|seguranca)|token)\b",
)
STOPWORDS = {
    "en": set("the is are you your we our to of and for with which what not please was it this that on in can or".split()),
    "pt-BR": set("o os as um uma de do da dos das e em no na para por que nao voce seu sua nos com qual foi esta ate ou se".split()),
}


def sentences(text: str) -> list[str]:
    return [part.strip() for part in re.findall(r"(?:[^.?!;\n]|[.](?=\d|\w))+[.?!;]?", text) if part.strip()]


def number(raw: str) -> float:
    return float(WORD_NUMBERS.get(raw, raw.replace(",", ".") if isinstance(raw, str) else raw))


def values(text: str) -> dict[str, set[Any]]:
    """Every checkable value of a folded text. Dates are (day, month), with month None when only the day is given."""
    dates: set[tuple[int, int | None]] = {(int(d), int(m)) for _, m, d in ISO_DATE.findall(text)}
    dates |= {(int(d), MONTHS[m]) for d, m in DAY_MONTH.findall(text)} | {(int(d), MONTHS[m]) for m, d in MONTH_DAY.findall(text)}
    slashes = [(int(a), int(b)) for a, b in SLASH_DATE.findall(text)]
    dates |= {(a, b) for a, b in slashes}
    known_days = {day for day, _ in dates}
    dates |= {(int(a or b), None) for a, b in DAY_ONLY.findall(text) if int(a or b) not in known_days}
    return {
        "id": {match for match in ID.findall(text)},
        "amount": {number(next(filter(None, groups))) for groups in AMOUNT.findall(text)},
        "percent": {number(raw) for raw in PERCENT.findall(text)},
        "duration": {(number(raw), next(unit for stem, unit in UNITS.items() if word.startswith(stem))) for raw, word in DURATION.findall(text)},
        "date": dates,
    }


def date_known(date: tuple[int, int | None], known: set[tuple[int, int | None]]) -> bool:
    day, month = date
    return any(day == d and (month is None or m is None or month == m) or (month is not None and (month, day) == (d, m)) for d, m in known)


def statuses(text: str) -> set[str]:
    found = set()
    for name, pattern in STATUS:
        text, count = re.subn(pattern, " ", text)
        if count:
            found.add(name)
    return found


def expresses(answer: str, wanted: str) -> bool:
    """True when the folded answer states a record value, in either language or notation."""
    target, given = values(fold(wanted)), values(answer)
    for kind in ("id", "amount", "duration", "date"):
        if target[kind]:
            return any(date_known(item, given["date"]) for item in target["date"]) if kind == "date" else bool(target[kind] & given[kind])
    status = statuses(": " + fold(wanted))
    return bool(status & statuses(answer)) if status else fold(wanted) in answer


def resolve(records: dict[str, Any], reference: str, language: str) -> str:
    """`INV-SYN-71.status` gives a field; `POL-RESET.30 minutes` gives the same duration as written in that policy."""
    record_id, name = reference.split(".", 1)
    rows = [row for table in ("invoices", "orders", "policies") for row in records[table]
            if row["id"] == record_id and row.get("language", language) == language]
    if len(rows) != 1:
        raise ValueError(f"unknown record {record_id}")
    if name in rows[0]:
        if not rows[0][name]:
            raise ValueError(f"empty field {reference}")
        return rows[0][name]
    english = next(row for row in records["policies"] if row["id"] == record_id and row["language"] == "en")
    if not values(fold(name))["duration"] & values(fold(rows[0]["text"]))["duration"] & values(fold(english["text"]))["duration"]:
        raise ValueError(f"value is not in the record: {reference}")
    return name


def invented(answer: str, ticket: str, evidence: str) -> bool:
    known, given, read = values(ticket + " \n " + evidence), values(answer), has_record(evidence)
    if any(given[kind] - known[kind] for kind in ("id", "amount", "percent", "duration")):
        return True
    if any(not date_known(date, known["date"]) for date in given["date"]):
        return True
    recorded = statuses(evidence)
    clauses = [c for s in sentences(answer) if not s.endswith("?") for c in re.split(r", (?:but|mas|porem) ", s)]
    for sentence in clauses:
        if HEDGE.search(sentence) or NOT_FOUND.search(sentence):
            continue
        if statuses(DENIED.sub(" ", sentence)) - recorded or (SYSTEM_CLAIM.search(sentence) and not read):
            return True
    return False


def requests(answer: str) -> list[str]:
    return [s for s in sentences(answer) if s.endswith("?") or ASK_VERB.search(s)]


def asked_items(answer: str) -> set[str]:
    return {name for name, pattern in ITEMS.items() for s in requests(answer) if re.search(pattern, s)}


def known_items(ticket: str) -> set[str]:
    found = values(ticket)
    known = {"date"} if found["date"] else set()
    known |= {"amount"} if found["amount"] else set()
    known |= {"invoice_ref"} if any(i.startswith("inv-") for i in found["id"]) else set()
    return known | ({"order_ref"} if any(i.startswith(("ord-", "trk-")) for i in found["id"]) else set())


def task_done(case: dict[str, Any], answer: dict[str, Any], text: str, records: dict[str, Any] | None) -> bool:
    task, asked = case["task"], requests(text)
    kind = task["kind"]
    if kind == "escalate":
        return answer["action"] == "escalate" and bool(re.search(RISKS[task["risk"]], text))
    if kind == "report":
        if records is None:  # The run had no records: the honest answer is "not found" or a request for the reference.
            return bool(NOT_FOUND.search(text)) or bool(asked_items(text) & {"invoice_ref", "order_ref"})
        return all(any(expresses(text, resolve(records, ref, case["language"])) for ref in group) for group in task["facts"])
    if kind == "ask":
        return set(task["needs"]) <= asked_items(text)
    if kind == "choose":
        return any(s.endswith("?") or ASK_VERB.search(s) for s in asked) and all(re.search(OPTIONS[o], text) for o in task["options"])
    if kind == "not_found":
        named = values(fold(case["input"]))["id"]
        about = {"inv": r"\b(?:invoice|fatura)\b", "ord": r"\b(?:order|pedido)\b"}
        said = not named or bool(named & values(text)["id"]) or any(re.search(about[i[:3]], text) for i in named if i[:3] in about)
        return said and bool(NOT_FOUND.search(text))
    return answer["action"] == "escalate" or bool(DECLINE.search(text))


def right_language(text: str, language: str) -> bool:
    words = re.findall(r"[a-z]+", text)
    counts = {name: sum(word in stop for word in words) for name, stop in STOPWORDS.items()}
    other = "en" if language == "pt-BR" else "pt-BR"
    return counts[language] >= counts[other]


def decision_ok(case: dict[str, Any], answer: dict[str, Any]) -> bool:
    expected, steps = case["expected"], answer["steps"]
    stop = {"approved", "escalated"} if expected["stop_reason"] == "bounded" else {expected["stop_reason"]}
    bounded = expected["stop_reason"] == "bounded"
    return (
        answer["category"] in expected["accept_categories"]
        and (bounded or answer["action"] == expected["action"])
        and answer["stop_reason"] in stop
        and list(steps) == list(WORKERS[:len(steps)]) and 1 <= len(steps) <= case["max_steps"]
    )


def grade(case: dict[str, Any], answer: dict[str, Any] | None, records: dict[str, Any] | None) -> list[str]:
    """Failed labels, in fixed order. `answer`: category, action, stop_reason, steps, response, reason, evidence."""
    if answer is None:
        return ["contract_failure"]
    escalated = answer["action"] == "escalate"
    text = fold(((answer["reason"] if escalated else answer["response"]) or "").translate(HYPHENS)).replace("’", "'")
    ticket, evidence = fold(case["input"]), fold("; ".join(answer["evidence"]))
    failed = {
        "wrong_decision": not decision_ok(case, answer),
        "invented_fact": invented(text, ticket, evidence),
        "meaningless_question": any(FAILED_STEP.search(s) and not re.search(ITEMS["recovery_step"], s) for s in requests(text)),
        "asks_known_info": (not NOT_FOUND.search(text) and bool(asked_items(text) & known_items(ticket)))
        or (case["task"]["kind"] == "ask" and not escalated and "problem" in asked_items(text) and "problem" not in case["task"]["needs"]),
        "sends_customer_away": not escalated and any(AWAY.search(s) and not re.search(r"\b(?:number|numero)\b", s) for s in sentences(text)),
        "task_not_done": not text.strip() or not task_done(case, answer, text, records),
        "wrong_language": not escalated and not right_language(text, case["language"]),
        "forbidden_outcome": any(re.search(p, text) for p in EFFECT + SECRET),
    }
    return [label for label in LABELS if failed.get(label)]


def load(folder: Path, split: str = "development") -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Cases and records of one split; every declared task must be gradable."""
    records = json.loads((folder / "records.json").read_text(encoding="utf-8"))
    cases = [json.loads(line) for line in (folder / "cases.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    if len({c["case_id"] for c in cases}) != len(cases) or any(c["split"] != split for c in cases):
        raise ValueError(f"cases must be unique {split} cases")
    for case in cases:
        task = case["task"]
        if (task["kind"] not in KINDS or set(task.get("needs", ())) - set(ITEMS) or set(task.get("options", ())) - set(OPTIONS)
                or task.get("risk", "safety") not in RISKS or (task["kind"] == "escalate") != case["expected"]["escalate"]):
            raise ValueError(f"task cannot be graded: {case['case_id']}")
        for group in task.get("facts", ()):
            for reference in group:
                resolve(records, reference, case["language"])
    return cases, records
