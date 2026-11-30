# Capstone starter — Track B · RAG Pipeline

**Seed repos to copy from (this is the design, not cheating):** `Session-3-RAG-in-Practice/solution` (RAG) + `Session-4-Evaluation/solution` (eval/golden set)

**Feature:** team-docs assistant with a golden retrieval set. The included
handbook is a small example corpus; replace or extend it with your own clean
`.md` and `.txt` documents.

**Track risk to manage:** corpus wrangling eats the clock — 10 clean docs beat 100 messy ones

## Run

Python 3.10+ is recommended. Offline mode uses the included sample handbook and
requires no API key:

```powershell
python -m pip install -r requirements.txt
python main.py "How many days of annual leave do full-time employees receive?"
python main.py "How do I build a spaceship?"
python main.py --eval
```

The answer includes citations, retrieved chunk IDs, estimated token usage, and
the budget consumed. Out-of-scope questions return an explicit "not found"
answer. The offline answer generator is deliberately extractive and the
hash-based vectors are a teaching substitute, not production semantic
embeddings.

To use Anthropic for answer generation, copy `.env.example` to `.env`, add your
API key, then run with `--model`. Keep `.env` private and uncommitted.

```powershell
Copy-Item .env.example .env
# Open .env and set ANTHROPIC_API_KEY to your key.
python main.py --model "How do I report a phishing email?"
```

You can use a different local corpus or tune retrieval:

```powershell
python main.py --docs "C:\path\to\handbook" --k 4 "What is the expense deadline?"
```

The input path includes a prompt-injection phrase guard and redacts common
email, phone, and card-number patterns before retrieval or generation. Output
JSON is validated, citations must refer to retrieved documents, repeated
questions are cached for the process lifetime, and the token budget trips
rather than just logging.

## Golden set

`data/golden.jsonl` tests six in-scope questions against expected documents and
one out-of-scope question. Run `python main.py --eval`; the command exits nonzero
if the retrieval score is below 80%. The current score measures retrieval and
out-of-scope behavior, not answer quality.

## Cost analysis

Token counts use a whitespace-based estimate (~1.3 tokens per word), not
provider-reported usage. Record input/output counts from real runs before
claiming a measured price.

| Line | Value | Where it came from |
|---|---|---|
| Calls per day (estimate) | 40 | Example internal handbook Q&A workload |
| Input tokens / call (measured) | Record `usage.input_tokens` from live runs | App meter |
| Output tokens / call (measured) | Record `usage.output_tokens` from live runs | App meter |
| Model + current rate | Check provider pricing when measuring | Provider pricing page |
| $ / month | calls × measured tokens × rate × 30 | Fill in from live runs |
| Lever at 10× scale | Cache repeated questions; improve embeddings/retrieval before expanding the corpus | S5 cache pattern |

## Limitations

- The included handbook is demonstration content, not company policy.
- Hash embeddings are not meaning-aware; exact keyword overlap is also required
  for relevance, so paraphrases may be missed.
- The cache is in-memory and cleared when the process exits.
- The injection and PII checks are heuristics, not complete security controls.
- Estimated token counts are useful for a rough budget guard, not billing.
