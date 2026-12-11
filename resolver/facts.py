"""Find numbers and dates in text, so replies can be checked against the looked-up facts."""

import re
from datetime import date

MONTHS = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7,
          "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
          "januar": 1, "februar": 2, "märz": 3, "mai": 5, "juni": 6, "juli": 7, "oktober": 10, "dezember": 12}

ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
DOT_DATE = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
WORD_DATE = re.compile(r"\b(\d{1,2})\.?\s+([A-Za-zäöüÄÖÜ]+)\s+(\d{4})\b")
US_DATE = re.compile(r"\b([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})\b")
# Signs are ignored on purpose: "-1.2 ct" in the data and "1.2 ct less" in a reply are the same fact.
NUMBER = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)?(?![\w])")


def safe_date(year: int, month: int, day: int) -> date | None:
    """Build a date, or return None if the parts are not a real date."""
    try:
        return date(year, month, day)
    except ValueError:
        return None


def extract_dates(text: str) -> tuple[set[str], str]:
    """Return all dates as ISO strings, and the text with those dates removed."""
    found = set()

    def keep(match_date: date | None) -> str:
        if match_date:
            found.add(match_date.isoformat())
        return " "

    text = ISO_DATE.sub(lambda m: keep(safe_date(int(m[1]), int(m[2]), int(m[3]))), text)
    text = DOT_DATE.sub(lambda m: keep(safe_date(int(m[3]), int(m[2]), int(m[1]))), text)
    text = WORD_DATE.sub(lambda m: keep(safe_date(int(m[3]), MONTHS[m[2].lower()], int(m[1])))
                         if m[2].lower() in MONTHS else m[0], text)
    text = US_DATE.sub(lambda m: keep(safe_date(int(m[3]), MONTHS[m[1].lower()], int(m[2])))
                       if m[1].lower() in MONTHS else m[0], text)
    return found, text


def extract_numbers(text: str) -> set[float]:
    """Return all numbers in the text; a German decimal comma counts as a decimal point."""
    return {float(raw.replace(",", ".")) for raw in NUMBER.findall(text)}


def values_in(text: str) -> tuple[set[str], set[float]]:
    """Return (dates, numbers) found in a text; numbers inside dates are not counted twice."""
    dates, rest = extract_dates(text)
    return dates, extract_numbers(rest)


def number_found(number: float, pool: set[float]) -> bool:
    """True if the number equals one in the pool (allowing for rounding to 0.1)."""
    return any(abs(number - other) < 0.051 for other in pool)


def ungrounded_values(reply: str, sources: str) -> list[str]:
    """List every date and number in the reply that does not appear in the sources."""
    reply_dates, reply_numbers = values_in(reply)
    source_dates, source_numbers = values_in(sources)
    missing = [d for d in sorted(reply_dates) if d not in source_dates]
    missing += [str(n) for n in sorted(reply_numbers) if not number_found(n, source_numbers)]
    return missing


def facts_present(reply: str, key_facts: list[str]) -> bool:
    """True if every key fact (a date, a number or an article id) appears in the reply."""
    reply_dates, reply_numbers = values_in(reply)
    for fact in key_facts:
        if fact.startswith("HC-"):
            if fact not in reply:
                return False
        elif ISO_DATE.fullmatch(fact):
            if fact not in reply_dates:
                return False
        elif not number_found(float(fact), reply_numbers):
            return False
    return True
