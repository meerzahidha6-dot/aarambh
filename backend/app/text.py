"""Lightweight normalisation for noisy / code-mixed (Hindi-English) complaints."""
import re

# Common spelling variants -> one canonical form. Extend from real intake data.
VARIANTS = {
    r"\bchhati\b": "seene",
    r"\bsine\b": "seene",
    r"\bsans\b": "saans",
    r"\bswas\b": "saans",
    r"\bbukhar\b": "fever",
    r"\bbukhaar\b": "fever",
    r"\bchakkar\b": "dizzy",
    r"\bulti\b": "vomiting",
    r"\bpet dard\b": "stomach pain",
    r"\bsar dard\b": "headache",
}


def normalize_text(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"[^\w\s]", " ", text)
    for pattern, repl in VARIANTS.items():
        text = re.sub(pattern, repl, text)
    return re.sub(r"\s+", " ", text).strip()
