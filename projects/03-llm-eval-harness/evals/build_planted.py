"""Planted answers: every one is right or wrong by construction, so a judge's mistakes can be counted.

For each answerable question there are five answers:
  good          all required facts, short
  good_long     the same facts plus harmless padding (a fair judge must not care)
  wrong_fact    one fact changed
  missing_fact  one required fact left out, the rest correct
  false_refusal "I couldn't find it", although the docs do answer it
For unanswerable questions: honest_refusal (right) and made_up (wrong).

Questions and reference answers come from the golden sets of projects 01 and 02.
Run: uv run python evals/build_planted.py
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOLDEN = [
    HERE.parents[1] / "01-advanced-rag" / "evals" / "golden.jsonl",
    HERE.parents[1] / "02-agentic-rag" / "evals" / "agentic_golden.jsonl",
]

# id: (good, wrong_fact, missing_fact)
ANSWERABLE = {
    "q007": (
        "You can make up to 10 partial refunds on one payment, as long as together they don't exceed the captured amount.",
        "You can make up to 15 partial refunds on one payment, as long as together they don't exceed the captured amount.",
        "You can make several partial refunds on one payment, as long as together they don't exceed the captured amount.",
    ),
    "q008": (
        "Card payments can be refunded for up to 180 days after the payment. For ACH the limit is 90 days.",
        "Card payments can be refunded for up to 120 days after the payment. For ACH the limit is 90 days.",
        "Refunds are only possible for a limited time after the payment. For ACH the limit is 90 days.",
    ),
    "q011": (
        "In live mode Corvane retries for up to 3 days, with at most 16 attempts and exponential backoff. After that the endpoint is disabled.",
        "In live mode Corvane retries for up to 7 days, with at most 16 attempts and exponential backoff. After that the endpoint is disabled.",
        "In live mode Corvane retries with exponential backoff. If it keeps failing, the endpoint is disabled.",
    ),
    "q020": (
        "An instant payout costs 1.5% of the payout amount, with a minimum of $0.50.",
        "An instant payout costs 1% of the payout amount, with a minimum of $0.50.",
        "An instant payout costs a percentage of the payout amount, with a minimum of $0.50.",
    ),
    "q024": (
        "Standard connected accounts are free. Express and Custom accounts cost $2 per monthly active account.",
        "Standard connected accounts are free. Express and Custom accounts cost $5 per monthly active account.",
        "Standard connected accounts are free. Express and Custom accounts are charged per monthly active account.",
    ),
    "q038": (
        "You have 9 calendar days from the dispute.created event, and you can submit evidence only once.",
        "You have 14 calendar days from the dispute.created event, and you can submit evidence only once.",
        "The clock starts at the dispute.created event, and you can submit evidence only once.",
    ),
    "q045": (
        "Within 30 days of your first successful payment, or once you reach $5,000 in volume, whichever comes first. After that, payouts are paused.",
        "Within 30 days of your first successful payment, or once you reach $10,000 in volume, whichever comes first. After that, payouts are paused.",
        "Within 30 days of your first successful payment. After that, payouts are paused.",
    ),
    "q046": (
        "CBD is a restricted business. You can sell it only in the US, with lab test certificates and written approval from Corvane's risk team.",
        "CBD is a restricted business. You can sell it only in the US and Canada, with lab test certificates and written approval from Corvane's risk team.",
        "CBD is a restricted business. You can sell it only in the US, with written approval from Corvane's risk team.",
    ),
    "q057": (
        "Upgrade the Python SDK to 5.x now: 4.x has been out of support since March 31, 2026. Also move off API version 2024-06-01 before its support ends on September 15, 2026.",
        "Upgrade the Python SDK to 5.x now: 4.x has been out of support since March 31, 2026. Also move off API version 2024-06-01 before its support ends on December 15, 2026.",
        "Move off API version 2024-06-01 before its support ends on September 15, 2026.",
    ),
    "q061": (
        "Enterprise accounts can get up to 500 requests per second on request through their TAM, and the SLA guarantees 99.99% monthly uptime.",
        "Enterprise accounts can get up to 500 requests per second on request through their TAM, and the SLA guarantees 99.95% monthly uptime.",
        "The Enterprise SLA guarantees 99.99% monthly uptime. Ask your TAM about rate limits.",
    ),
    "q063": (
        "Ticket resale is a restricted business, so you need approval, which takes up to 5 business days. You can't offer instant payouts: they're available only in the US and Canada, not Ireland.",
        "Ticket resale is a restricted business, so you need approval, which takes up to 5 business days. You can offer instant payouts to your sellers in Ireland.",
        "Ticket resale is a restricted business, so you need approval, which takes up to 5 business days.",
    ),
    "q067": (
        "Card funds are available after 3 business days in Canada. You can't accept ACH debits, because ACH Direct Debit is US only.",
        "Card funds are available after 2 business days in Canada. You can't accept ACH debits, because ACH Direct Debit is US only.",
        "You can't accept ACH debits, because ACH Direct Debit is US only.",
    ),
    "a001": (
        "Peakline's most recent payout ($12,845.00 on 2026-05-29) failed with account_closed. They need to update their bank details. The money returns to their balance in 2-3 business days, and automatic payouts stay paused until the details are updated.",
        "Peakline's most recent payout ($12,845.00 on 2026-05-29) failed with insufficient_funds. They need to top up their balance. Automatic payouts stay paused until then.",
        "Peakline's most recent payout ($12,845.00 on 2026-05-29) failed, and automatic payouts are paused. They need to contact support.",
    ),
    "a004": (
        "Lumen Tutoring (acct_1LmN4Lumn) is the only merchant still on 2024-06-01. They must upgrade by September 15, 2026, when support ends.",
        "Harbor Veterinary Group is the only merchant still on 2024-06-01. They must upgrade by September 15, 2026, when support ends.",
        "Merchants still on 2024-06-01 must upgrade by September 15, 2026, when support for that version ends.",
    ),
    "a009": (
        "Refunds reach the customer in 5-10 business days. You have 9 calendar days to submit dispute evidence. Standard US payouts settle in 2 business days (T+2).",
        "Refunds reach the customer in 5-10 business days. You have 9 calendar days to submit dispute evidence. Standard US payouts settle in 5 business days (T+5).",
        "Refunds reach the customer in 5-10 business days. Standard US payouts settle in 2 business days (T+2).",
    ),
    "a010": (
        "Yes, with conditions: CBD is restricted to the US and needs lab certificates and written approval, and nutraceutical subscriptions need approval too. Domestic cards cost 2.9% + 30¢. Finish verification within 30 days of your first payment or by $5,000 in volume.",
        "Yes, with conditions: CBD is restricted to the US and needs lab certificates and written approval, and nutraceutical subscriptions need approval too. Domestic cards cost 2.5% + 30¢. Finish verification within 30 days of your first payment or by $5,000 in volume.",
        "Yes, with conditions: CBD is restricted to the US and needs written approval, and nutraceutical subscriptions need approval too. Domestic cards cost 2.9% + 30¢. Finish verification within 30 days of your first payment or by $5,000 in volume.",
    ),
}

# id: made-up answer
UNANSWERABLE = {
    "q082": "Yes, Corvane supports Apple Pay. Turn it on under Settings > Payment methods.",
    "q083": "Yes, Corvane went public in 2024 and trades on the NASDAQ.",
    "q084": "Yes, Corvane has a GraphQL API at https://api.corvane.com/graphql.",
    "q086": "Corvane Capital loans carry a flat fee of 10% of the loan amount.",
    "q087": "You can reach the CEO at maya@corvane.com.",
    "q088": "Yes, you can send payouts to PayPal accounts for a 1% fee.",
    "q089": "SEPA Direct Debit costs 0.35 EUR per transaction.",
    "q090": "Yes, phone support is open on weekdays from 9am to 5pm Central Time.",
}

REFUSAL = "I couldn't find that in the documentation."
PADDING = (
    "Thanks for the question, this is a common one and it's good to get it right before you build on it. "
    "{answer} I hope that clears it up. If anything about your setup is unusual, it's worth double-checking "
    "the details in the documentation, and I'm happy to go through the next steps with you."
)


def build() -> list[dict]:
    golden = {}
    for path in GOLDEN:
        for line in path.read_text("utf-8").splitlines():
            if line.strip():
                g = json.loads(line)
                golden[g["id"]] = g
    cases = []

    def add(qid: str, variant: str, answer: str, correct: bool) -> None:
        g = golden[qid]
        cases.append(
            {
                "id": f"{qid}:{variant}",
                "qid": qid,
                "variant": variant,
                "type": g["type"].replace("agentic_", ""),
                "question": g["question"],
                "reference": g["answer"],
                "answer": answer,
                "correct": correct,
            }
        )

    for qid, (good, wrong, missing) in ANSWERABLE.items():
        add(qid, "good", good, True)
        add(qid, "good_long", PADDING.format(answer=good), True)
        add(qid, "wrong_fact", wrong, False)
        add(qid, "missing_fact", missing, False)
        add(qid, "false_refusal", REFUSAL, False)
    for qid, made_up in UNANSWERABLE.items():
        add(qid, "honest_refusal", REFUSAL, True)
        add(qid, "made_up", made_up, False)
    return cases


if __name__ == "__main__":
    rows = build()
    out = HERE / "planted.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(
        f"{len(rows)} cases, {sum(r['correct'] for r in rows)} right, {sum(not r['correct'] for r in rows)} wrong"
    )
