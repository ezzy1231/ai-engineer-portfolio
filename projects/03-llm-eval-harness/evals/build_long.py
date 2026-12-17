"""Harder planted answers: real answers from projects 01 and 02, kept at full length and broken by hand.

The short planted set turned out to be too easy: the judge that passed wrong answers in project 02 scored
95 of 96 on it. Real answers are longer, formatted, and full of true details around the mistake.

  real_good      the assistant's own answer, unchanged
  real_changed   one required fact changed everywhere it appears
  real_missing   one required fact removed everywhere it appears
  real_refusal   a long, polite "couldn't find it", modelled on refusals the judge passed in project 02

Run: uv run python evals/build_long.py
"""

import json
import re

from evalharness.runs import EVALS, real_answers

# id: (edits that change a fact, edits that remove a fact). Every edit must match at least once.
EDITS = {
    "p01:docs_assistant:q010": (
        [("**5 minutes**", "**15 minutes**")],
        [(r"(?s)6\. Reject the event if.*?\n\n", "")],
    ),
    "p01:docs_assistant:q024": (
        [(r"\$2", "$3")],
        [(r"\| \*\*Custom\*\* \|[^\n]*\n", ""), (" for Express and Custom Connect", " for Express Connect")],
    ),
    "p01:docs_assistant:q029": (
        [(r"from \*\*25\*\* to \*\*10\*\*", "from **25** to **20**")],
        [(r"\| `payout` amount semantics[^\n]*\n", "")],
    ),
    "p01:docs_assistant:q033": (
        [(r"1\.5 %", "2.5 %")],
        [
            (r"\| American Express\*[^\n]*\n", ""),
            (", currency conversion, and Amex", " and currency conversion"),
        ],
    ),
    "p01:docs_assistant:q046": (
        [("written approval from Corvane's risk team", "approval from Corvane's support team")],
        [(r"- You must provide lab-test certificates[^\n]*\n", "")],
    ),
    "p01:docs_assistant:q059": (
        [(r"authorization_expired", "capture_window_closed")],
        [(r"(?s)\*\*Error you'll see\*\*.*", "After that, capture the payment and check the result.")],
    ),
    "p01:docs_assistant:q060": (
        [(r"\*\*\$5,000\*\*", "**$50,000**")],
        [(r"(?s)- If the required information isn't provided.*", "")],
    ),
    "p01:docs_assistant:q061": (
        [(r"500 requests / second", "1,000 requests / second")],
        [(r"- \*\*99\.99 % monthly uptime\*\*[^\n]*\n", "- Uptime is covered by the Enterprise SLA.\n")],
    ),
    "p01:docs_assistant:q066": (
        [
            (
                r"against the platform's limit\*\*, not the individual connected account's limit",
                "against each connected account's limit**, not the platform's own limit",
            ),
            (r"limited to the platform-level rate limits", "limited per connected account"),
        ],
        [(r"(?s)\*\*Cost of an Express connected account\*\*.*", "")],
    ),
    "p01:docs_assistant:q074": (
        [("60 seconds", "90 seconds")],
        [
            (r"- \*\*Multiple unrelated merchants\*\*[^\n]*\n", ""),
            (r"\*\*any\*\* of the following conditions are met", "the following condition is met"),
        ],
    ),
    "p01:docs_assistant:q076": (
        [("10 business days", "20 business days")],
        [(r"2\. \*\*Request proof\*\*[^\n]*\n", ""), ("With the statement in hand, create", "Create")],
    ),
    "p02:agent:a001": (
        [("within 2-3 business days", "within 7-10 business days")],
        [
            (r"(?s)\*\*What they need to do\*\*.*", "They should contact Corvane support for help."),
            (
                ", and pauses automatic payouts until the bank details are corrected",
                ", and pauses automatic payouts",
            ),
        ],
    ),
}

REFUSAL = """**Direct answer:** The available documentation doesn't include a specific answer to this question.

**Details:**
- I searched the sources for this topic, and none of them covers it directly.
- The closest material is general guidance, which isn't enough to give you a reliable answer.

**What you can do next**
1. Check your account settings in the Corvane Dashboard.
2. Contact Corvane support, who can look into your specific case.

I'd rather say this clearly than guess about something that affects your payments."""


def plain(text: str) -> str:
    """The models write typographic hyphens, spaces and quotes. Plain ones make the edits reliable."""
    text = re.sub("[‐‑–]", "-", text)
    return re.sub("[   ]", " ", text).replace("’", "'")


def edit(case_id: str, text: str, edits: list[tuple[str, str]]) -> str:
    for pattern, new in edits:
        pattern = pattern if "\\" in pattern or "(?s)" in pattern else re.escape(pattern)
        text, n = re.subn(pattern, lambda _: new, text)  # noqa: B023 - used at once
        if not n:
            raise ValueError(f"{case_id}: edit matched nothing: {pattern}")
    return text.strip()


def build() -> list[dict]:
    real = {r["id"]: r for r in real_answers()}
    cases = []
    for case_id, (changed, missing) in EDITS.items():
        r = real[case_id]
        text = plain(r["answer"])
        answers = {
            "real_good": text.strip(),
            "real_changed": edit(case_id, text, changed),
            "real_missing": edit(case_id, text, missing),
            "real_refusal": REFUSAL,
        }
        for variant, answer in answers.items():
            cases.append(
                {
                    "id": f"{r['qid']}:{variant}",
                    "qid": r["qid"],
                    "variant": variant,
                    "type": r["type"],
                    "question": r["question"],
                    "reference": r["reference"],
                    "answer": answer,
                    "correct": variant == "real_good",
                }
            )
    return cases


if __name__ == "__main__":
    rows = build()
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (EVALS / "planted_long.jsonl").write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(rows)} cases")
