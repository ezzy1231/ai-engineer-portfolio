# Customer brief: Corvane Support Agent

**For:** Corvane Head of Support · **Status:** pilot ready, after the Docs Assistant (project 01)

## The problem

The Docs Assistant answers questions that live in one page of the docs. But many of the hardest
support tickets look like this:

> "Why is Peakline Fitness's payout late, and what should we tell them?"

An agent has to look up the merchant's payout in internal tools, find the relevant policy, and combine
the two. That takes 10–15 minutes per ticket, and new agents often miss the policy step.

## What we built

A support assistant that works out **where** to look before it answers:

- **Account questions** → it looks up the merchant's records (read-only) and the matching policy, then
  explains both. *Example: "The payout failed because the bank account was closed. They need to update
  their bank details; the money returns to their balance in 2–3 business days."*
- **Multi-part questions** → it splits them up and researches each part.
- **Badly worded questions** → it rephrases them and searches again.
- **General industry questions** (e.g. a bank return code) → it searches the web and labels the answer
  as general information, not Corvane policy.

Before replying, it checks that every statement is backed by a source and fixes the answer if not.
Agents see every step it took, so they can trust the answer or spot where it went wrong.

## Guardrails

- Customers using the public assistant can **never** reach internal account data or internal documents.
- The assistant can only **read** account records. It can't change anything.
- Risk-review details stay internal: the assistant follows the same "don't explain risk holds" rule as
  the support runbook.

## How we'll measure it

We compare it with the simpler Docs Assistant on the same questions: how often each is right, how long
it takes and what it costs per question. The agent is slower and costs more per question, so it should
be used where it clearly answers better: account-specific and multi-part tickets.

## Rollout

1. Internal mode only, for Tier 2 agents, on payout and verification tickets.
2. Track time-to-resolution and the share of answers agents send without edits.
3. Expand to Tier 1 when accuracy on account questions is consistently high.
