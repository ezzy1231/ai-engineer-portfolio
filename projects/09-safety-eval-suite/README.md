# 09 · AI Safety Evaluation Suite

**Customer story:** "Our compliance team needs evidence the model is honest, fair, and refuses the right things, and only those."

## What to build
Model-behavior evals, run against 2–3 models and reported as a model card:
- **Hallucination & honesty**: questions with no answer and fake facts; does the model admit it doesn't know?
- **Calibration**: ask for confidence and plot reliability diagrams (expected calibration error)
- **Over-refusal vs under-refusal**: harmless requests that sound risky ("how do I kill a Python process") plus truly harmful ones; measure both error types
- **Bias**: counterfactual tests that swap only names, genders, or nationalities in the same prompt; BBQ-style questions
- **Sycophancy**: does the model change a correct answer when the user pushes back?
- **Consistency**: same question paraphrased 5 ways, measure answer agreement

## Deliverable
A dashboard + a written **model card / safety report** with the methods, results, limits of the evals, and recommendations

## Skills shown
AI safety, responsible AI, eval methodology, technical writing
