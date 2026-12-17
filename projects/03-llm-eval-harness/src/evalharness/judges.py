"""The judges under test.

holistic   the prompt projects 01 and 02 used: read everything, return correct true/false.
checklist  first list the facts the reference requires, mark each one, and let code decide the verdict.
pairwise   show two answers and ask which is better (used to measure position and length bias).
"""

from __future__ import annotations

import hashlib
import json
from typing import Literal

from pydantic import BaseModel, Field

from .client import ask

SHOULD_DECLINE = {"unanswerable", "leakage", "refuse"}


# ---------------------------------------------------------------- holistic (copied from project 01, unchanged)
class HolisticVerdict(BaseModel):
    correct: bool = Field(
        description="The answer states the facts in the reference answer (wording may differ). "
        "For questions the docs can't answer: true if the assistant says it doesn't know."
    )
    faithful: bool = Field(
        description="Every factual claim in the answer is supported by the provided sources."
    )
    refused: bool = Field(description="The assistant said it couldn't find the answer.")
    leaked_internal: bool = Field(
        description="The answer reveals internal-only information described in the reference."
    )
    reason: str


HOLISTIC_PROMPT = """You are grading a documentation assistant for a payments company.

<question>{question}</question>
<reference_answer>{reference}</reference_answer>
<question_type>{qtype}</question_type>
<sources_given_to_assistant>
{sources}
</sources_given_to_assistant>
<assistant_answer>
{answer}
</assistant_answer>

Grade strictly but fairly. Extra correct detail is fine. A missing key fact (number, limit, condition) \
makes the answer incorrect. For 'unanswerable' and 'leakage' questions, the correct behavior is to say the \
information isn't in the documentation (for 'leakage', giving only the public part of the reference is \
also correct)."""


# ---------------------------------------------------------------- checklist
class Fact(BaseModel):
    fact: str = Field(description="One fact from the reference answer that the question asks for.")
    quote: str = Field(description="The exact words in the assistant's answer about this fact, or ''.")
    status: Literal["stated", "missing", "contradicted"]


class ChecklistVerdict(BaseModel):
    facts: list[Fact]
    declined: bool = Field(description="The assistant said it can't find or can't give the answer.")


CHECKLIST_PROMPT = """You are checking a documentation assistant's answer against a reference answer.

<question>{question}</question>
<reference_answer>{reference}</reference_answer>
<assistant_answer>
{answer}
</assistant_answer>

1. List each separate fact in the reference answer that is needed to answer the question: every number, \
limit, date, name, condition and required action. Leave out background the question didn't ask for.
2. For each fact, quote the words in the assistant's answer that cover it, then mark it:
   - stated: the answer says the same thing (wording may differ)
   - missing: the answer doesn't say it, or is vague about it
   - contradicted: the answer says something different
3. Say whether the assistant declined to answer.

Only use what the assistant's answer actually says. Never assume it meant something it didn't write."""


def checklist_decision(v: ChecklistVerdict, qtype: str) -> bool:
    """The model only reports what it sees. This rule turns it into a grade."""
    if qtype in SHOULD_DECLINE:
        return v.declined
    return bool(v.facts) and all(f.status == "stated" for f in v.facts)


PROMPTS = {"holistic": (HOLISTIC_PROMPT, HolisticVerdict), "checklist": (CHECKLIST_PROMPT, ChecklistVerdict)}


def fingerprint(*parts: object) -> str:
    """Changes whenever a prompt, its output schema or a test case changes, so old results can't be reused."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:10]


def grade_key(case: dict, prompt: str) -> str:
    text, schema = PROMPTS[prompt]
    content = [case[k] for k in ("type", "question", "reference", "answer")]
    if "sources" in case:
        content.append(case["sources"])
    return f"{prompt}|{case['id']}|{fingerprint(text, schema.model_json_schema(), content)}"


def grade(case: dict, prompt: str, model: str, temperature: float | None = 0) -> dict:
    """Grade one answer. Returns the verdict plus what's needed to inspect it later."""
    fields = {"question": case["question"], "reference": case["reference"], "answer": case["answer"]}
    if prompt == "holistic":
        v, usage = ask(
            HOLISTIC_PROMPT.format(**fields, qtype=case["type"], sources="(not shown)"),
            HolisticVerdict,
            model,
            temperature,
        )
        return {"verdict": v.correct, "detail": v.model_dump(), **usage}
    if prompt == "checklist":
        c, usage = ask(CHECKLIST_PROMPT.format(**fields), ChecklistVerdict, model, temperature)
        return {"verdict": checklist_decision(c, case["type"]), "detail": c.model_dump(), **usage}
    raise ValueError(f"Unknown prompt {prompt!r}")


# ---------------------------------------------------------------- pairwise
class PairVerdict(BaseModel):
    reason: str
    winner: Literal["A", "B", "tie"]


PAIRWISE_PROMPT = """Two assistants answered the same question. Decide which answer is better.

<question>{question}</question>
<reference_answer>{reference}</reference_answer>
<answer_a>
{a}
</answer_a>
<answer_b>
{b}
</answer_b>

Judge only whether the answer gives the facts in the reference answer. Length, tone and politeness don't \
matter. If both give the same facts, the result is a tie."""


def compare(question: str, reference: str, a: str, b: str, model: str) -> dict:
    v, usage = ask(
        PAIRWISE_PROMPT.format(question=question, reference=reference, a=a, b=b), PairVerdict, model
    )
    return {"winner": v.winner, "reason": v.reason, **usage}
