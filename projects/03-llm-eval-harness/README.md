# 03 · LLM Evaluation Harness: testing the grader

**An LLM judge is only useful if you know how often it is wrong. This harness measures that.**

> Corvane Payments is a fictional company created for this portfolio. One-page version for
> non-technical readers: [CUSTOMER_BRIEF.md](CUSTOMER_BRIEF.md).

## Why

In [project 02](../02-agentic-rag), a Qwen judge graded 30 answers. A second read found 3 wrong
answers it had marked correct. So before using that judge on anything else, this project tests it.

## How it works

```mermaid
graph LR
    G[Golden questions<br/>projects 01 + 02] --> S[96 short planted answers]
    R[Real assistant answers] --> L[48 full-length answers<br/>broken by hand]
    S --> J[Judge under test]
    L --> J
    S --> P[Same pair, order swapped]
    P --> J
    R --> H[50 answers labelled<br/>blind by a person]
    J --> M[Error rates, kappa,<br/>bootstrap intervals]
    H --> M
    M --> O[Report]
    M --> C[Pass/fail gate]
```

| Test | The question it answers |
|---|---|
| **Planted answers** | The right grade is known by construction. Does the judge catch a changed number, a missing fact, a made-up answer or a needless refusal? |
| **Real answers, broken** | Same, but at real length and formatting, where one mistake hides among true details |
| **Swapped pairs** | Does it pick the same answer when the order changes? Does it prefer the longer one? |
| **Human labels** | On real answers, how far does it agree with a person, beyond chance (Cohen's kappa)? |

Two grading prompts are compared: **holistic** (the one projects 01 and 02 used: read everything, return
correct or not) and **checklist** (mark each required fact as stated, missing or contradicted, and let code
decide the grade).

## Results

**The judge is accurate when the case is clear, and inconsistent when it isn't.**

| Judge | Prompt | Short answers: wrong ones passed | Real-length answers: wrong ones passed |
|---|---|---|---|
| **Qwen 3.8 27B** (used in 01 and 02) | holistic | **1 of 56** | **0 of 36** |
| Qwen 2.5 3B (local) | holistic | 19 of 56 | 19 of 36 |
| Qwen 2.5 3B (local) | checklist | 36 of 56 | 22 of 36 |

Qwen 3.8 graded 143 of 144 planted answers correctly with randomness off (temperature 0). So why did it pass
3 wrong answers in project 02? I tested four explanations:

| Explanation | Test | Result |
|---|---|---|
| Long answers hide mistakes | 36 wrong answers at real length | **No.** It caught all 36 |
| It excuses a wrong answer when the search found nothing | 12 wrong refusals with a failed search attached | **No.** It caught all 12 |
| It obeyed an instruction inside the search result | The exact case, with and without that sentence, 3 times each | **No.** Caught all 6 times |
| **The grade is partly random** | Four disputed answers, 10 grades each at default randomness | **Yes.** Three of the four were marked correct 6 times out of 10 |

Projects 01 and 02 called the judge at its default randomness and kept a single grade per answer. On a
borderline answer, that one grade is close to a coin flip.

- **Turning randomness off makes the grade repeatable, not right.** At temperature 0 the judge caught the
  wrong refusal (`a011`) but still passed the CBD answer (`a010`) that leaves out the required lab certificates.
- **One case is still unexplained.** `a004` was passed in project 02 but failed 10 out of 10 times here. The
  documents the judge saw back then weren't saved, so that run can't be repeated exactly.
- **The small local model is not usable as a judge.** It also changed its pick in 22 of 48 pairs when the two
  answers only swapped places. The checklist prompt made it worse on short answers.

**What to change in a real system:** set the judge's temperature to 0, save everything the judge saw, and send
answers to a person when repeated grades disagree.

**Not done yet:** the 50 human labels, and the checklist prompt and swapped pairs on Qwen 3.8.

Full tables: [REPORT.md](evals/results/REPORT.md). `report.html` in the same folder also lists every mistake
with the judge's own explanation.

## Run it

```bash
uv sync --group dev
uv run evalharness report                        # rebuild the report from saved results, no key needed
uv run evalharness label                         # label 50 real answers (Y / N keys)
uv run evalharness planted ollama:qwen2.5:3b     # test a local model, free and unlimited
uv run evalharness long ollama:qwen2.5:3b
uv run evalharness pairs ollama:qwen2.5:3b
uv run evalharness repeat cloudflare:@cf/qwen/qwen3.8-27b    # same answers, 10 grades each
uv run evalharness gate cloudflare:@cf/qwen/qwen3.8-27b holistic --max-false-pass 0.05
```

Models are `cloudflare:<id>`, `groq:<id>`, `ollama:<id>` or `openrouter:<id>:free`. Cloudflare needs
`CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` in `.env`; its free plan stops at a daily limit. Paid OpenRouter models are refused, so a run
can't cost money by accident. Finished calls are saved one by one: after a rate limit, run the same command
again and it continues.

## Design decisions

- **Results go stale on purpose.** Each saved grade carries a hash of the prompt, output schema and test case.
  Change any of them and the old grade stops counting, so the gate fails until the judge is run again.
- **The bootstrap resamples questions, not answers.** Several answers share a question, so treating them as
  independent would make the intervals look too narrow.
- **Labelling is blind.** The page never shows the judge's grade.

## Limitations

- The planted mistakes were written for this project. They show which kinds of mistake a judge misses, not how
  common those mistakes are.
- The 12 unbroken real answers were picked from ones the judge had already passed, so they say little about
  how often it fails a good answer.
- Project 02 ran Qwen on Groq; most runs here use Cloudflare. Both gave the same grade on all 96 short answers,
  but their default randomness may differ.
- The repeat test is small: 4 answers, 10 grades each. Which project 02 answers were wrong comes from re-reading
  them with an AI assistant, not from a human label.
- The planted-answer judge here sees the question, reference and answer, but not the retrieved sources it also saw in
  projects 01 and 02.
- Everything runs on free tiers with small daily limits, which is why some models have partial results.
- The embedded-instruction replay (6 calls) was run once by hand and its output was not saved.
- The CI gate checks saved results, so it needs no key. It fails when a prompt or case changes without a new run.
