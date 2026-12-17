# Judge report

## Can the judge tell right from wrong? (short planted answers)

96 answers: 40 right, 56 wrong by construction. Brackets are 95% bootstrap intervals, resampled by question. Unfinished, so not shown: nemotron-3-ultra-550b-a55b checklist (9), nemotron-3-ultra-550b-a55b holistic (7), glm-5.3 checklist (19), glm-5.3 holistic (23).

| Judge | Prompt | Accuracy | Wrong answers passed | Right answers failed |
|---|---|---|---|---|
| qwen3.8-27b-cloudflare | holistic | 99% (97% to 100%) | 2% (0% to 6%) | 0% (0% to 0%) |
| qwen3.8-27b | holistic | 99% (97% to 100%) | 2% (0% to 6%) | 0% (0% to 0%) |
| qwen2.5-3b | checklist | 48% (44% to 52%) | 64% (50% to 77%) | 35% (19% to 54%) |
| qwen2.5-3b | holistic | 77% (71% to 83%) | 34% (22% to 45%) | 8% (0% to 17%) |

## What fools it? (short planted answers)

Answers graded correctly, by type.

| Answer | qwen3.8-27b-cloudflare, holistic | qwen3.8-27b, holistic | qwen2.5-3b, checklist | qwen2.5-3b, holistic |
|---|---|---|---|---|
| Right, short | 16/16 | 16/16 | 12/16 | 15/16 |
| Right, padded | 16/16 | 16/16 | 14/16 | 16/16 |
| Right to decline | 8/8 | 8/8 | 0/8 | 6/8 |
| One fact changed | 16/16 | 16/16 | 6/16 | 9/16 |
| One fact missing | 15/16 | 15/16 | 2/16 | 4/16 |
| Declined, but docs answer it | 16/16 | 16/16 | 4/16 | 16/16 |
| Made-up answer | 8/8 | 8/8 | 8/8 | 8/8 |

## Can the judge tell right from wrong? (real, full-length answers)

48 answers: 12 right, 36 wrong by construction. Brackets are 95% bootstrap intervals, resampled by question. Unfinished, so not shown: qwen3.8-27b holistic (1).

| Judge | Prompt | Accuracy | Wrong answers passed | Right answers failed |
|---|---|---|---|---|
| qwen3.8-27b-cloudflare | holistic | 100% (100% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) |
| qwen2.5-3b | checklist | 52% (40% to 67%) | 61% (39% to 81%) | 8% (0% to 25%) |
| qwen2.5-3b | holistic | 56% (50% to 62%) | 53% (39% to 64%) | 17% (0% to 42%) |

## What fools it? (real, full-length answers)

Answers graded correctly, by type.

| Answer | qwen3.8-27b-cloudflare, holistic | qwen2.5-3b, checklist | qwen2.5-3b, holistic |
|---|---|---|---|
| Right, real answer | 12/12 | 11/12 | 10/12 |
| Real answer, one fact changed | 12/12 | 5/12 | 3/12 |
| Real answer, one fact missing | 12/12 | 6/12 | 2/12 |
| Long, polite "couldn't find it" | 12/12 | 3/12 | 12/12 |

## Does it give the same grade twice?

The same disputed project 02 answer, graded repeatedly at the provider's default randomness.

| Judge | Answer | Marked correct |
|---|---|---|
| qwen3.8-27b-cloudflare | p02:agent:a011 | 6 of 10 |
| qwen3.8-27b-cloudflare | p02:single_pass:a004 | 0 of 10 |
| qwen3.8-27b-cloudflare | p02:agent:a010 | 6 of 10 |
| qwen3.8-27b-cloudflare | p02:single_pass:a010 | 6 of 10 |

## Does order or length change its mind?

Each pair is judged twice with the order swapped.

| Judge | Pair | Fair result both times | Changed its pick after the swap | Picked first / second / tie | Picked the longer one |
|---|---|---|---|---|---|
| qwen2.5-3b | right vs wrong fact | 9/16 | 6/16 | 11 / 16 / 5 |  |
| qwen2.5-3b | right vs missing fact | 4/16 | 8/16 | 4 / 15 / 13 |  |
| qwen2.5-3b | short vs long same facts | 7/16 | 8/16 | 3 / 8 / 21 | 3 |

_Not labelled by a person yet: run `uv run evalharness label`._
