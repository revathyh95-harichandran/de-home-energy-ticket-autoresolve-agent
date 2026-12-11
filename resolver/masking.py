"""Hide personal data in ticket text before anything is sent to a language model."""

import hashlib
import re

# Patterns for values we can recognise by their shape. Order matters: IBAN before phone.
PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
    ("IBAN", re.compile(r"\bDE\d{2}(?:\s?\d{4}){4}\s?\d{2}\b")),
    ("CUSTOMER_NO", re.compile(r"\bKD-\d{6}\b")),
    ("PHONE", re.compile(r"(?:\+49|\b0)\s?\d{2,4}[\s/-]?\d{5,9}\b")),
    ("ADDRESS", re.compile(r"\b[A-ZÄÖÜ][\wäöüß-]*(?:straße|str\.|weg|ring|allee|platz|gasse|damm|ufer)\s\d+[\w-]*",
                           re.IGNORECASE)),
    ("POSTCODE", re.compile(r"\b\d{5}\s+(?=[A-ZÄÖÜ][a-zäöüß])")),
]


def customer_ref(customer_id: str) -> str:
    """Turn a customer id into an opaque reference that the model may see."""
    digest = hashlib.sha256(f"ticket-mask-v1:{customer_id}".encode("utf-8")).hexdigest()
    return f"CREF-{digest[:10]}"


def mask_known_values(text: str, known: dict[str, str]) -> tuple[str, int]:
    """Replace values we already know from the account (name, email, phone, address)."""
    count = 0
    # Longest values first, so a full name is replaced before a part of it.
    for kind, value in sorted(known.items(), key=lambda item: -len(item[1] or "")):
        if value and value in text:
            count += text.count(value)
            text = text.replace(value, f"[{kind.upper()}]")
    return text, count


def mask_patterns(text: str) -> tuple[str, int]:
    """Replace emails, IBANs, customer numbers, phones, street addresses and postcodes by shape."""
    count = 0
    for label, pattern in PATTERNS:
        text, hits = pattern.subn(f"[{label}] " if label == "POSTCODE" else f"[{label}]", text)
        count += hits
    return text, count


def mask_text(text: str, known: dict[str, str] | None = None) -> tuple[str, int]:
    """Mask a ticket: first known account values, then anything that looks personal."""
    text, known_hits = mask_known_values(text, known or {})
    text, pattern_hits = mask_patterns(text)
    return text, known_hits + pattern_hits
