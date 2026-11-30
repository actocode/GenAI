# Cost Analysis — a required section of your capstone README (S5's napkin)

Fill from **measured** numbers (your meter / trace), not vibes.

| Line | Value | Where it came from |
|---|---|---|
| Calls per day (estimate) | ____ | usage guess — state your assumption |
| Input tokens / call (measured) | ____ | your meter, averaged over your real runs |
| Output tokens / call (measured) | ____ | your meter |
| Model + current rate | ____ | provider pricing page, checked today |
| **$ / month** | **____** | calls × tokens × rate × 30 |
| Lever at 10× scale | ____ | one of: cache (S5) · route to cheaper tier (S5) · trim context (S3/S5) |

## Filled example (support-reply drafter, Track A)
40 replies/day · ~900 in + ~250 out tokens/call · mid-tier model at $3/$15 per MTok
→ 40 × (900×3 + 250×15)/1e6 × 30 ≈ **$7.7/month**. 10× lever: semantic cache on near-duplicate tickets (S5 showed ~30–60% hit rates on FAQ-like traffic).
