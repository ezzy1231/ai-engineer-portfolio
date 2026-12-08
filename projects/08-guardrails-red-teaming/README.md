# 08 · LLM Guardrails & Automated Red-Teaming (AI Security)

**Customer story:** "Before we launch our customer-facing assistant, security wants proof it can't be hijacked or leak data."

## What to build
- **Input guardrails**: prompt-injection / jailbreak classifier, PII detection and redaction (Presidio), topic restrictions
- **Output guardrails**: PII leak check, groundedness check, policy check, schema validation
- **Indirect prompt injection** defenses for RAG and agents: instructions hidden in retrieved docs, tickets, web pages
- Least-privilege tool design: allow-lists, approval for risky actions, no secrets in context
- **Automated red-team**: an attacker LLM generates and mutates attacks; also use **garak** or **PyRIT**
- Map test cases to the **OWASP Top 10 for LLM Applications**

## Evaluation
- **Attack success rate** before and after each defense layer
- **False-positive rate** on 200 normal requests (guardrails that block real users fail too)
- Added latency per guardrail

## Skills shown
AI security, threat modeling, defense-in-depth, adversarial testing
