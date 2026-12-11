"""Synthetic customers and installations for a fictional home-energy provider."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
from faker import Faker

BRANDENBURG = [("14467", "Potsdam"), ("03046", "Cottbus"), ("14770", "Brandenburg an der Havel"),
               ("15230", "Frankfurt (Oder)"), ("16515", "Oranienburg"), ("15711", "Königs Wusterhausen")]

STATUS_SHARES = {"active": 0.72, "contract_signed": 0.05, "site_survey": 0.05,
                 "installation_scheduled": 0.09, "installed": 0.04, "grid_registration": 0.05}


def make_phone(rng: np.random.Generator) -> str:
    """Build a German-looking phone number in one of two common formats."""
    if rng.random() < 0.5:
        return f"+49 1{rng.integers(50, 79)} {rng.integers(1000000, 99999999)}"
    return f"0{rng.integers(30, 399)} {rng.integers(100000, 9999999)}"


def make_email(first: str, last: str, rng: np.random.Generator) -> str:
    """Build an email address; umlauts are spelled out because addresses rarely contain them."""
    local = f"{first}.{last}".lower().replace(" ", "")
    for umlaut, plain in {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}.items():
        local = local.replace(umlaut, plain)
    return f"{local}{rng.integers(1, 99)}@example.org"


def make_postcode(rng: np.random.Generator, fake: Faker) -> tuple[str, str]:
    """Pick a postcode and city: half Berlin, a fifth Brandenburg, the rest elsewhere in Germany."""
    roll = rng.random()
    if roll < 0.5:
        return str(rng.integers(10115, 14199)), "Berlin"
    if roll < 0.7:
        return BRANDENBURG[rng.integers(0, len(BRANDENBURG))]
    return fake.postcode(), fake.city()


def make_customers(n: int, rng: np.random.Generator, start: date) -> pd.DataFrame:
    """Create n customers with contact data, language and tariff."""
    fake_de, fake_en = Faker("de_DE"), Faker("en_GB")
    fake_de.seed_instance(42)
    fake_en.seed_instance(42)
    rows = []
    for i in range(n):
        language = "de" if rng.random() < 0.7 else "en"
        fake = fake_de if language == "de" else fake_en
        first, last = fake.first_name(), fake.last_name()
        postcode, city = make_postcode(rng, fake_de)
        rows.append({
            "customer_id": f"C{i + 1:05d}",
            "customer_number": f"KD-{rng.integers(100000, 999999)}",
            "name": f"{first} {last}",
            "email": make_email(first, last, rng),
            "phone": make_phone(rng),
            "address": fake_de.street_address(),
            "postcode": postcode,
            "city": city,
            "language": language,
            "tariff": "dynamic" if rng.random() < 0.35 else "fixed",
            "signup_date": start - timedelta(days=int(rng.integers(60, 900))),
        })
    return pd.DataFrame(rows)


def pick_status(rng: np.random.Generator) -> str:
    """Draw an installation status using the shares in STATUS_SHARES."""
    names = list(STATUS_SHARES)
    return str(rng.choice(names, p=list(STATUS_SHARES.values())))


def pick_blocked_reason(status: str, rng: np.random.Generator) -> str | None:
    """Decide whether a not-yet-active installation is stuck, and why."""
    if status == "grid_registration" and rng.random() < 0.7:
        return "waiting_for_grid_operator"
    if status == "installation_scheduled" and rng.random() < 0.2:
        return "waiting_for_grid_operator"
    if status in ("contract_signed", "site_survey") and rng.random() < 0.3:
        return "missing_documents"
    return None


def make_installations(customers: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Give every customer one installation with products and a pipeline status."""
    rows = []
    for customer_id in customers["customer_id"]:
        status = pick_status(rng)
        scheduled = None
        if status == "installation_scheduled":
            scheduled = date(2026, 12, 1) + timedelta(days=int(rng.integers(0, 75)))
        has_battery = rng.random() < 0.75
        rows.append({
            "customer_id": customer_id,
            "pv_kwp": round(float(rng.uniform(4, 15)), 1),
            "battery_kwh": float(rng.choice([5.0, 7.5, 10.0, 15.0])) if has_battery else 0.0,
            "heat_pump": bool(rng.random() < 0.3),
            "wallbox": bool(rng.random() < 0.35),
            "status": status,
            "scheduled_date": scheduled,
            "blocked_reason": pick_blocked_reason(status, rng),
        })
    return pd.DataFrame(rows)
