"""Deterministic word lists: safety words (checked before any model) and escalation words."""

import re

# Safety: danger to people or property. A hit sends the ticket straight to a person.
SAFETY_TERMS = [
    "brandgeruch", "rauch", "qualm", "funken", "feuer", "brennt", "stromschlag", "wasser",
    "tropft", "undicht", "smoke", "smoking", "sparks", "spark", "burning", "fire", "electric shock",
    "water", "leaking", "leak",
]
# Error codes that come with an automatic shutdown (see help-center article on error codes).
SAFETY_CODES = ["E330", "F401"]

# Cancellation, legal threats and strong anger: a person should answer these.
ESCALATION_TERMS = [
    "kündigen", "kündige", "kündigung", "anwalt", "verbraucherzentrale", "beschwerde", "frechheit",
    "unverschämt", "sauer", "cancel", "cancellation", "lawyer", "consumer protection", "complaint",
    "unacceptable", "fed up",
]


def find_terms(text: str, terms: list[str]) -> list[str]:
    """Return the terms that appear in the text as whole words (case does not matter)."""
    lowered = text.lower()
    return [term for term in terms if re.search(rf"\b{re.escape(term)}\b", lowered)]


def safety_hits(text: str) -> list[str]:
    """Return safety words and shutdown error codes found in the ticket."""
    codes = [code for code in SAFETY_CODES if re.search(rf"\b{code}\b", text, re.IGNORECASE)]
    return find_terms(text, SAFETY_TERMS) + codes


def escalation_hits(text: str) -> list[str]:
    """Return cancellation, legal and anger words found in the ticket."""
    return find_terms(text, ESCALATION_TERMS)
