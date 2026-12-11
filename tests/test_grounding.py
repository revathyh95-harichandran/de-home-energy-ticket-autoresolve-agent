"""The grounding check finds numbers and dates in many formats."""

from resolver.facts import facts_present, ungrounded_values

SOURCES = '{"consumption_kwh": 491, "previous": 277, "avg_price_ct_kwh": 37.7, "paid_on": "2026-11-21"}'


def test_formats_of_the_same_date_match():
    """ISO, German and English date formats all count as the same date."""
    for reply in ["paid on 2026-11-21", "am 21.11.2026 gezahlt", "am 21. November 2026", "on November 21, 2026"]:
        assert ungrounded_values(reply, SOURCES) == [], reply


def test_german_decimal_comma():
    """37,7 in a German reply is the same number as 37.7 in the data."""
    assert ungrounded_values("Preis 37,7 ct/kWh, Verbrauch 491 kWh", SOURCES) == []


def test_invented_values_are_listed():
    """A number or date that is not in the sources is reported."""
    assert ungrounded_values("You used 520 kWh; paid on 2026-11-25", SOURCES) == ["2026-11-25", "520.0"]


def test_key_facts():
    """All key facts must appear; article ids are matched as text."""
    assert facts_present("491 kWh vs 277 kWh at 37,7 ct (HC-16)", ["491", "277", "37.7"])
    assert not facts_present("491 kWh at 37.7 ct", ["491", "277", "37.7"])
    assert facts_present("See HC-04", ["HC-04"])
