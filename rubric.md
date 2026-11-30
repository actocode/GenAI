# GENAI-201 Capstone Rubric (SD) — 100 points

Your SELF-review: after the independent build, score your own repo against each criterion — honestly — before adding it to your portfolio. Record the scores in your README.

## 1. Scope & shipping — 25
- **25–20** One clearly-scoped feature, runs end-to-end from the README's steps.
- **19–10** Runs, but scope drifted or setup needs hand-holding.
- **9–0** Diagram-ware: plans and slides, no working run.

## 2. Engineering quality — 25
- **25–20** Reuses sprint repos cleanly; model outputs validated (S1); errors handled (retry/fallback where it matters).
- **19–10** Works but fragile — raw JSON trusted, or copy-paste without adaptation.
- **9–0** No validation; happy-path only.

## 3. Guardrails & safety — 20
- **20–16** At least one S6 guard live (injection/PII/output check) + a budget/iteration cap.
- **15–8** Guard exists but token-gesture (not on the real input path).
- **7–0** No guards.

## 4. Cost analysis — 15
- **15–12** Measured tokens from own runs → honest $/month + one 10×-scale lever.
- **11–6** Estimate given but not from measurements.
- **5–0** No numbers.

## 5. Docs & honesty — 15
- **15–12** Clear README (run steps, scores, cost note); known limitations stated up front.
- **11–6** README runs, but vague on gaps.
- **5–0** Claims of completeness the code doesn't back.

**Note:** honest gaps score UP under criterion 5 — "I didn't do X, here's the risk" is engineering, not failure.
