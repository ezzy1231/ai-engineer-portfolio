# Customer brief: Corvane Docs Assistant

**For:** Corvane Head of Support and VP Developer Experience · **Status:** pilot ready

## The problem

Corvane's support team spends much of its day answering questions that are already in the docs:
webhook signatures, rate limits, payout timing, refund rules. Developers wait hours for answers they
could get in seconds, and agents copy-paste the same replies.

## What we built

An assistant that answers questions from Corvane's own documentation, in two modes:

- **Public docs mode** for developers on the docs site. It only ever sees public pages.
- **Internal support mode** for support agents. It can also use runbooks, the escalation policy and
  incident postmortems.

Every answer links to the exact page and section it came from, so an agent or developer can check it
in one click. When the docs don't cover a question, the assistant says so and points to support
instead of guessing.

## How we know it works

We wrote 91 test questions covering everyday questions, tricky ones (old values that have since
changed, similar-sounding numbers), questions that need two pages, internal-only questions, and
questions the docs can't answer. We tested six search approaches on these. The one we chose found a correct page in its
top 5 results for 99% of answerable questions, and ranked it first 91% of the time. The exact scores
are in the project README.

We also checked that **no internal document is ever shown in public mode**: on every question tested,
public mode returned zero internal documents.

## What it costs to run

Searching runs on Corvane's own servers at no per-question cost. Each question makes one call to
Claude, which writes the answer from the pages found. Clearly off-topic questions are stopped before
that call.

## Rollout plan

1. **Week 1–2:** internal support mode for 10 Tier 1 agents; agents rate each answer (helpful / not).
2. **Week 3–4:** fix gaps the ratings reveal (missing docs, unclear pages); re-run the test set.
3. **Week 5:** public docs mode on the docs site behind a "Beta" label, with a feedback button.
4. **Ongoing:** every docs change re-runs the test set automatically, so a doc edit can't silently
   break answers.

## Risks and how we handle them

| Risk | Mitigation |
|---|---|
| Wrong answer about fees or limits | Citations on every claim; agents verify before sending; weekly review of low-rated answers |
| Internal information shown to customers | Internal documents are filtered out before the AI sees them, not just hidden by instructions |
| Outdated docs | The assistant prefers the most recently updated page and mentions changes; docs owners get a monthly "most-cited pages" report |
| Questions outside the docs | Refused with a pointer to support |
