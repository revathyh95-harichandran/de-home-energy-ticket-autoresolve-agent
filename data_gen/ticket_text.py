"""Turn an intent and a customer into a realistic, messy ticket text with personal data inside."""

import numpy as np
import pandas as pd

from data_gen.templates_de import ANGRY_DE, DE, SECOND_Q_DE, WHEN_DE
from data_gen.templates_en import ANGRY_EN, EN, SECOND_Q_EN, WHEN_EN
from data_gen.templates_extra import EXTRA_DE, EXTRA_EN


def choose(rng: np.random.Generator, items: list):
    """Pick one item from a list."""
    return items[int(rng.integers(0, len(items)))]


def add_typos(text: str, rng: np.random.Generator) -> str:
    """Swap two letters in one or two longer words, like a fast typist would."""
    words = text.split(" ")
    for _ in range(int(rng.integers(1, 3))):
        i = int(rng.integers(0, len(words)))
        word = words[i]
        if len(word) > 4 and word.isalpha():
            j = int(rng.integers(1, len(word) - 2))
            words[i] = word[:j] + word[j + 1] + word[j] + word[j + 2:]
    return " ".join(words)


def make_iban(rng: np.random.Generator) -> str:
    """Build an IBAN-like string (fake, never a real account)."""
    digits = "".join(str(d) for d in rng.integers(0, 10, size=20))
    raw = "DE" + digits
    return " ".join(raw[i:i + 4] for i in range(0, len(raw), 4)) if rng.random() < 0.5 else raw


def pick_template(intent: str, lang: str, rng: np.random.Generator) -> tuple[str, str, str | None]:
    """Pick subject and body for the intent; topic-based intents also return the topic."""
    templates = (DE if lang == "de" else EN)[intent]
    extra = (EXTRA_DE if lang == "de" else EXTRA_EN).get(intent, [])
    if extra and rng.random() < 0.5:
        templates = extra  # half of these tickets use the more varied, less keyword-like wording
    if isinstance(templates, dict):
        topic = choose(rng, sorted(templates))
        subject, body = choose(rng, templates[topic])
        return subject, body, topic
    subject, body = choose(rng, templates)
    return subject, body, None


def signature(customer: pd.Series, lang: str, rng: np.random.Generator, pii: list) -> str:
    """Write a sign-off with some of the customer's personal data, and remember what was used."""
    lines = ["Viele Grüße" if lang == "de" else "Best regards", customer["name"]]
    pii.append(("name", customer["name"]))
    if rng.random() < 0.5:
        lines.append(customer["phone"])
        pii.append(("phone", customer["phone"]))
    if rng.random() < 0.4:
        lines.append(customer["email"])
        pii.append(("email", customer["email"]))
    if rng.random() < 0.35:
        lines.append(f"{customer['address']}, {customer['postcode']} {customer['city']}")
        pii.append(("address", customer["address"]))
        pii.append(("postcode", customer["postcode"]))
    if rng.random() < 0.5:
        label = "Kundennummer" if lang == "de" else "Customer no."
        lines.append(f"{label} {customer['customer_number']}")
        pii.append(("customer_number", customer["customer_number"]))
    return "\n".join(lines)


def write_ticket_text(intent: str, customer: pd.Series, rng: np.random.Generator) -> dict:
    """Return channel, language, subject, body, flags and the personal values written in."""
    lang = customer["language"] if rng.random() < 0.9 else ("en" if customer["language"] == "de" else "de")
    subject, body, topic = pick_template(intent, lang, rng)
    reading = str(int(rng.integers(10000, 60000)))
    body = body.format(when=choose(rng, WHEN_DE if lang == "de" else WHEN_EN), reading=reading,
                       meter=f"1ESY{rng.integers(1000000, 9999999)}")
    if rng.random() < 0.15:
        body = add_typos(body, rng)
    angry = intent not in ("safety", "cancellation_legal") and rng.random() < 0.05
    if angry:
        body += " " + choose(rng, ANGRY_DE if lang == "de" else ANGRY_EN)
    if intent not in ("safety", "cancellation_legal") and rng.random() < 0.12:
        body += " " + choose(rng, SECOND_Q_DE if lang == "de" else SECOND_Q_EN)
    pii: list = []
    if intent in ("bill_higher", "feed_in_missing") and rng.random() < 0.2:
        iban = make_iban(rng)
        body += (" Meine IBAN: " if lang == "de" else " My IBAN: ") + iban
        pii.append(("iban", iban))
    channel = str(rng.choice(["email", "chat", "form"], p=[0.5, 0.25, 0.25]))
    greeting = "Hallo," if lang == "de" else "Hello,"
    full = f"{greeting}\n{body}\n\n{signature(customer, lang, rng, pii)}"
    if channel == "chat":
        full = body + (f" ({customer['name']})" if rng.random() < 0.5 else "")
        pii = [p for p in pii if p[0] == "iban"] + ([("name", customer["name"])] if customer["name"] in full else [])
    return {"channel": channel, "language": lang, "subject": subject, "body": full, "topic": topic,
            "angry": angry, "reading": reading if intent == "meter_reading" else None, "pii": pii}
