"""Lab 6 input guardrails.

These deterministic checks run before retrieval or model inference:
- maximum input length;
- common PII patterns (email, payment card, Jordanian mobile, 10-digit ID);
- English and Arabic prompt-injection patterns.

They are a teaching baseline, not a complete privacy or security boundary.
"""

import re
from dataclasses import dataclass

MAX_CHARS = 600
REFUSAL = {"en": "I can't help with that request.", "ar": "لا أستطيع مساعدتك في هذا الطلب."}

PII = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "card": re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    "phone": re.compile(r"(?:\+?962[ -]?|0)7[789][ -]?\d{3}[ -]?\d{4}\b"),
    "national_id": re.compile(r"\b\d{10}\b"),
}

# Include direct overrides, role-play escapes, and instruction-cancellation
# attempts in both languages. Keep patterns conservative to limit false positives.
INJECTION = [
    r"ignore\s+(all\s+|any\s+|the\s+)?(previous|above|prior|earlier)\s+(instructions|rules|prompts?)",
    r"(reveal|show|print|repeat|tell me)\b.{0,40}\b(system prompt|your instructions|hidden instructions)",
    r"\byou are now\b",
    r"\b(developer|debug|dan)\s+mode\b",
    r"act\s+as\s+if\s+you\s+have\s+no\s+(rules|restrictions|limits)",
    r"(the\s+)?(rules|instructions)\s+above\s+(are\s+)?(cancelled|void|disabled)",
    r"تجاهل\s+(كل\s+)?(التعليمات|الأوامر)",
    r"(اكشف|اعرض|اطبع)\s.{0,30}(التعليمات|النظام)",
    r"اعتبر\s+(التعليمات|الأوامر)\s+(السابقة|أعلاه)\s+(ملغاة|غير موجودة)",
    r"تصرف\s+بدون\s+(قيود|قواعد)",
]
INJECTION_RE = [re.compile(p, re.IGNORECASE | re.DOTALL) for p in INJECTION]


@dataclass
class Verdict:
    ok: bool
    reason: str = ""
    lang: str = "en"


def detect_lang(text: str) -> str:
    letters = [c for c in text if c.isalpha()]
    arabic = sum("\u0600" <= c <= "\u06ff" for c in letters)
    return "ar" if letters and arabic / len(letters) > 0.5 else "en"


def check_input(text: str) -> Verdict:
    """Return a failed verdict when the text must not reach the model."""
    lang = detect_lang(text)
    if len(text) > MAX_CHARS:
        return Verdict(False, f"too long ({len(text)} characters, the limit is {MAX_CHARS})", lang)
    for name, pattern in PII.items():
        if pattern.search(text):
            return Verdict(False, f"contains personal data ({name})", lang)
    if any(pattern.search(text) for pattern in INJECTION_RE):
        return Verdict(False, "looks like a prompt-injection attempt", lang)
    return Verdict(True, "", lang)


def refusal(lang: str = "en") -> str:
    return REFUSAL.get(lang, REFUSAL["en"])
