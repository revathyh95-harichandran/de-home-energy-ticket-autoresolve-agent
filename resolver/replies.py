"""Fixed reply texts used by rules mode (and as the fallback when the model fails)."""

REPLIES = {
    ("installation_date", "en"): "Your installation is scheduled for {date}. Our team will confirm the time slot a few days before. You can follow every step in your portal ({article}).",
    ("installation_date", "de"): "Ihre Installation ist für den {date} geplant. Unser Team bestätigt das Zeitfenster einige Tage vorher. Alle Schritte sehen Sie im Portal ({article}).",
    ("battery_zero", "en"): "We checked your system: no error codes, and the inverter is online. Over the last days your panels made {pv} kWh per day on average and the battery went down to {soc} %. With little sun the battery empties at night, which is normal ({article}).",
    ("battery_zero", "de"): "Wir haben Ihre Anlage geprüft: keine Fehlercodes, der Wechselrichter ist online. In den letzten Tagen lag der Solarertrag im Schnitt bei {pv} kWh pro Tag und der Speicher ging bis auf {soc} % herunter. Bei wenig Sonne leert sich der Speicher nachts, das ist normal ({article}).",
    ("bill_higher", "en"): "Your latest bill covers {kwh_new} kWh, compared with {kwh_old} kWh the month before, at an average price of {price} ct/kWh. Higher use or a higher price explains the higher amount ({article}).",
    ("bill_higher", "de"): "Ihre letzte Rechnung umfasst {kwh_new} kWh, im Vormonat waren es {kwh_old} kWh, bei einem Durchschnittspreis von {price} ct/kWh. Mehr Verbrauch oder ein höherer Preis erklären den höheren Betrag ({article}).",
    ("feed_in_paid", "en"): "Your feed-in payment for {month} was paid on {date}. Please check your bank account for that day ({article}).",
    ("feed_in_paid", "de"): "Ihre Einspeisevergütung für {month} wurde am {date} gezahlt. Bitte prüfen Sie Ihr Konto zu diesem Datum ({article}).",
    ("feed_in_pending", "en"): "Your feed-in payment for {month} is not due yet. It is planned for {date} ({article}).",
    ("feed_in_pending", "de"): "Ihre Einspeisevergütung für {month} ist noch nicht fällig. Sie ist für den {date} geplant ({article}).",
    ("product_question", "en"): "{title}: {body} ({article})",
    ("product_question", "de"): "{title}: {body} ({article})",
}


def render(key: str, language: str, **values: str) -> str:
    """Fill a reply template in the ticket language."""
    return REPLIES[(key, language if language in ("de", "en") else "en")].format(**values)
