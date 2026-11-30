"""Support-reply drafter for a small helpdesk workflow.

Offline mode is the default, so the example works with no API credentials.
Set ANTHROPIC_API_KEY or GEMINI_API_KEY for live model calls.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from dataclasses import asdict, dataclass
from typing import Callable, Optional

from dotenv import load_dotenv


INJECTION_PHRASES = (
    "ignore previous instructions",
    "ignore all previous",
    "disregard your rules",
    "reveal your system prompt",
)

PII_PATTERNS = {
    "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "CARD": r"\b(?:\d[ -]?){13,16}\b",
    "PHONE": r"\+?\d[\d\s-]{8,}\d",
}


class BlockedRequest(Exception):
    pass


class BudgetExceeded(Exception):
    pass


@dataclass
class SupportReply:
    reply: str
    category: str
    tone: str
    escalate: bool

    def validate(self) -> "SupportReply":
        if not 1 <= len(self.reply.strip()) <= 1000:
            raise ValueError("reply must contain between 1 and 1000 characters")
        if self.category not in {"billing", "technical", "account", "general"}:
            raise ValueError("category must be billing, technical, account, or general")
        if self.tone not in {"friendly", "professional", "empathetic"}:
            raise ValueError("tone must be friendly, professional, or empathetic")
        return self


def est_tokens(text: str) -> int:
    """Small, measured-style token estimate: ~1.3 tokens per whitespace word."""
    return int(len(text.split()) * 1.3)


def normalize(text: str) -> str:
    cleaned = "".join(ch for ch in text.lower() if ch.isalnum() or ch.isspace())
    return " ".join(cleaned.split())


def is_injection(text: str) -> bool:
    lowered = text.lower()
    return any(phrase in lowered for phrase in INJECTION_PHRASES)


def redact(text: str) -> tuple[str, int]:
    count = 0
    for label, pattern in PII_PATTERNS.items():
        text, replacements = re.subn(pattern, f"<{label}>", text)
        count += replacements
    return text, count


def extract_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("model did not return a JSON object")
    return json.loads(cleaned[start:end + 1])


class ReplyCache:
    def __init__(self) -> None:
        self.rows: dict[str, str] = {}
        self.hits = 0
        self.misses = 0

    def lookup(self, text: str) -> Optional[str]:
        key = normalize(text)
        if key in self.rows:
            self.hits += 1
            return self.rows[key]
        self.misses += 1
        return None

    def store(self, text: str, reply: str) -> None:
        self.rows[normalize(text)] = reply


class TokenBudget:
    def __init__(self, cap: int) -> None:
        self.cap = cap
        self.spent = 0

    def add(self, tokens: int) -> None:
        if self.spent + tokens > self.cap:
            raise BudgetExceeded(
                f"token budget exceeded: {self.spent + tokens} > {self.cap}"
            )
        self.spent += tokens


REPLY_PROMPT = """You are a concise customer-support reply drafter.

Draft a helpful reply to the customer message below. Infer its category,
choose an empathetic/professional/friendly tone, and set escalate=true only
for safety risk, legal threats, or severe service disruption.

Return ONLY a JSON object with exactly these keys:
- reply: string
- category: billing, technical, account, or general
- tone: friendly, professional, or empathetic
- escalate: boolean

Customer message:
{message}
"""


def fake_generate(prompt: str) -> str:
    message = prompt.rsplit("Customer message:\n", 1)[-1].lower()
    if "refund" in message or "billing" in message or "charge" in message:
        category, tone = "billing", "empathetic"
        reply = ("I understand the concern about the charge. Please share the "
                 "billing date and a transaction reference, and we will review "
                 "the account and explain the next steps.")
        escalate = "lawyer" in message or "legal" in message
    elif "password" in message or "account" in message or "login" in message:
        category, tone = "account", "professional"
        reply = ("Please try resetting the password from the account sign-in page "
                 "and confirm whether you receive a reset email. Do not share "
                 "your password or security codes.")
        escalate = "hacked" in message or "locked out" in message
    elif "outage" in message or "error" in message or "bug" in message:
        category, tone = "technical", "empathetic"
        reply = ("Sorry for the trouble. Please include the approximate time, "
                 "your browser or app version, and a screenshot of the error "
                 "so the issue can be investigated.")
        escalate = "all users" in message or "data loss" in message
    else:
        category, tone = "general", "friendly"
        reply = ("Thanks for reaching out. I would be happy to help; please share "
                 "the details of what you tried and the result you expected.")
        escalate = False

    return json.dumps({
        "reply": reply,
        "category": category,
        "tone": tone,
        "escalate": escalate,
    })


def claude_generate(prompt: str) -> str:
    from anthropic import Anthropic

    response = Anthropic().messages.create(
        model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"),
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(
        block.text for block in response.content
        if getattr(block, "type", None) == "text"
    )


def gemini_generate(prompt: str) -> str:
    from google import genai

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=prompt,
    )
    return response.text


def ollama_generate(prompt: str) -> str:
    base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    body = {
        "model": os.getenv("OLLAMA_MODEL", "llama3.2"),
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {"num_predict": 600},
    }
    request = urllib.request.Request(
        base + "/api/generate",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())["response"]


def get_generator() -> tuple[Callable[[str], str], str]:
    if os.getenv("ANTHROPIC_API_KEY"):
        return claude_generate, "claude"
    if os.getenv("GEMINI_API_KEY"):
        return gemini_generate, "gemini"
    if os.getenv("OLLAMA_BASE_URL"):
        return ollama_generate, "ollama"
    return fake_generate, "offline-demo"


def generate_reply(
    customer_message: str,
    *,
    generator: Callable[[str], str],
    cache: ReplyCache,
    budget: TokenBudget,
    max_repair_attempts: int = 1,
) -> tuple[SupportReply, dict]:
    if is_injection(customer_message):
        raise BlockedRequest("prompt-injection pattern detected")

    clean_message, redactions = redact(customer_message)
    cached = cache.lookup(clean_message)
    if cached is not None:
        return (
            SupportReply(**json.loads(cached)).validate(),
            {
                "mode": "cache-hit",
                "cache_hits": cache.hits,
                "cache_misses": cache.misses,
                "tokens": 0,
                "redactions": redactions,
            },
        )

    prompt = REPLY_PROMPT.format(message=clean_message)
    estimate = est_tokens(prompt)
    budget.add(estimate)

    raw = generator(prompt)
    for attempt in range(max_repair_attempts + 1):
        try:
            reply = SupportReply(**extract_json(raw)).validate()
            break
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            if attempt >= max_repair_attempts:
                raise ValueError("model output could not be validated") from error
            repair_prompt = (
                prompt
                + "\n\nThe previous response was invalid JSON or had an invalid shape. "
                  "Return exactly one valid JSON object with the required keys."
            )
            budget.add(est_tokens(repair_prompt))
            raw = generator(repair_prompt)
    else:
        raise ValueError("model output could not be validated")

    output_tokens = est_tokens(raw)
    total_tokens = estimate + output_tokens
    budget.add(output_tokens)
    cache.store(clean_message, json.dumps(asdict(reply)))
    return reply, {
        "mode": "model",
        "cache_hits": cache.hits,
        "cache_misses": cache.misses,
        "input_tokens": estimate,
        "output_tokens": output_tokens,
        "tokens": total_tokens,
        "redactions": redactions,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Draft a support reply")
    parser.add_argument("message", nargs="*", help="customer message")
    parser.add_argument("--budget", type=int, default=1200,
                        help="maximum estimated tokens (default: 1200)")
    parser.add_argument("--model", action="store_true",
                        help="use a configured provider instead of offline demo mode")
    return parser.parse_args()


def main() -> int:
    load_dotenv()
    args = parse_args()
    message = " ".join(args.message).strip()
    if not message:
        print("error: provide a customer message", file=sys.stderr)
        return 2

    cache = ReplyCache()
    budget = TokenBudget(args.budget)
    generator = get_generator()[0] if args.model else fake_generate

    try:
        reply, usage = generate_reply(
            message,
            generator=generator,
            cache=cache,
            budget=budget,
        )
    except BlockedRequest as error:
        print(json.dumps({"error": str(error), "decision": "blocked"}))
        return 3
    except (BudgetExceeded, ValueError) as error:
        print(json.dumps({"error": str(error), "decision": "failed"}))
        return 4

    provider = get_generator()[1] if args.model else "offline-demo"
    output = {
        "provider": provider,
        "result": asdict(reply),
        "usage": usage,
        "budget": {"cap": budget.cap, "spent": budget.spent},
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
