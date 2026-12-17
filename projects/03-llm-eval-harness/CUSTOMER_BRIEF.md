# Customer brief: can we trust the AI that grades our AI?

**For:** Corvane Head of Support · **Follows:** the Docs Assistant (01) and Support Agent (02)

## The problem

Corvane's assistants answer customer questions about money. Nobody has time to read every answer, so a
second AI grades them. In project 02 that grader marked some wrong answers as right, which made the
score look better than it was.

If the grader can't be trusted, nobody can say whether a change made the assistant better or worse.

## What we built

A test for the grader itself:

1. **Answers where we already know the grade.** We wrote right answers, then broke copies of them: one
   number changed, one fact removed, or an answer made up. The grader should catch every broken one.
2. **The same comparison in both orders.** A fair grader picks the same answer when they swap places,
   and doesn't prefer an answer because it is longer.
3. **A person's opinion.** Someone grades 50 real answers without seeing what the AI said, and we
   measure how often the two agree.
4. **An automatic stop.** If someone changes the grading instructions, the change can't be merged until
   the grader passes the test again.

## What we found

The grader got 143 of 144 test answers right. But on borderline answers it changes its mind: given the same
wrong answer ten times, it marked it correct six times. So a single grade is not enough for those. We now
recommend fixed settings for the grader, and a person for the answers it can't agree with itself on.

## What it doesn't do

It tells you how often the grader is wrong. It doesn't make the assistants better, and a person should
still read a sample of answers, above all the ones about payouts and fees.
