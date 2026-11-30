# Production-Readiness Checklist — your self-check before publishing

Walk all ten on your own build and record honest ticks in your README; unticked items with a stated risk score better than false ticks (see rubric §5).

1. [ ] Every model output is **validated** before use (parse + schema check, S1).
2. [ ] Failures **retry with backoff**; a fallback answer exists (S1).
3. [ ] At least one **input guard** is live on the real path (injection/PII, S6).
4. [ ] A **budget or iteration cap** stops runaway loops/spend (S2/S5).
5. [ ] **Tokens are metered** — you can state tokens/call from your runs (S5).
6. [ ] Secrets come from **env/config**, not source (S0 discipline).
7. [ ] A **trace or log line** exists per model call (who/what/tokens, S6).
8. [ ] Any write action is **idempotent or dry-runnable** (S8) — N/A for read-only features.
9. [ ] A **one-paragraph runbook**: how to start it, and what to check when it misbehaves.
10. [ ] **Known limitations** are written down (top 3).
