"""The 25 help-center articles, each in English and German."""

import pandas as pd

# (topic key, EN title, EN body, DE title, DE body)
ARTICLES = [
    ("battery_night", "Why is my battery empty in the morning?",
     "Your battery powers the house in the evening and at night. When the sun is weak it may not refill during the day, so 0 % in the morning is normal and not a fault.",
     "Warum ist mein Speicher morgens leer?",
     "Der Speicher versorgt abends und nachts das Haus. Bei wenig Sonne wird er tagsüber nicht voll, daher sind 0 % am Morgen normal und kein Defekt."),
    ("winter_yield", "Low solar yield in autumn and winter",
     "Short days and a low sun mean your system makes much less power from October to February. This is expected and does not mean the panels are broken.",
     "Geringer Solarertrag im Herbst und Winter",
     "Kurze Tage und tiefe Sonne bedeuten von Oktober bis Februar deutlich weniger Strom. Das ist normal und kein Zeichen für defekte Module."),
    ("dynamic_tariff", "The dynamic tariff explained",
     "With the dynamic tariff your price follows the exchange price hour by hour. Using power when it is cheap, for example at night or on windy days, lowers your bill.",
     "Der dynamische Tarif erklärt",
     "Beim dynamischen Tarif folgt Ihr Preis stündlich dem Börsenpreis. Wenn Sie Strom nutzen, wenn er günstig ist, etwa nachts oder bei Wind, sinkt Ihre Rechnung."),
    ("meter_reading", "How to send a meter reading",
     "Send the reading with the meter number and the date you read it. Our metering team records it and corrects the bill if needed.",
     "So senden Sie einen Zählerstand",
     "Senden Sie den Stand mit Zählernummer und Ablesedatum. Unser Messstellen-Team trägt ihn ein und korrigiert bei Bedarf die Rechnung."),
    ("installation_steps", "The steps of your installation",
     "Contract signed, site survey, installation date, installation, grid registration, active. Each step is shown in your customer portal.",
     "Die Schritte Ihrer Installation",
     "Vertrag, Vor-Ort-Termin, Installationstermin, Installation, Netzanmeldung, aktiv. Jeden Schritt sehen Sie im Kundenportal."),
    ("feed_in_timing", "When is the feed-in payment made?",
     "Feed-in payments for a month are made around the 20th of the following month. A missing grid registration blocks the payment until it is done.",
     "Wann wird die Einspeisevergütung gezahlt?",
     "Die Vergütung für einen Monat wird um den 20. des Folgemonats gezahlt. Eine fehlende Netzanmeldung blockiert die Zahlung, bis sie erledigt ist."),
    ("grid_registration", "What is the grid registration?",
     "After installation the local grid operator must register your system. This can take several weeks and we cannot speed it up.",
     "Was ist die Netzanmeldung?",
     "Nach der Installation muss der Netzbetreiber Ihre Anlage anmelden. Das kann mehrere Wochen dauern und wir können es nicht beschleunigen."),
    ("wallbox_solar", "Charging your car with solar power",
     "In solar mode the wallbox only charges with surplus power. On cloudy days charging is slow; switch to fast mode if you need the car soon.",
     "Auto mit Solarstrom laden",
     "Im Solarmodus lädt die Wallbox nur mit Überschuss. An trüben Tagen geht das langsam; wechseln Sie in den Schnellmodus, wenn Sie das Auto bald brauchen."),
    ("heat_pump_settings", "Heat pump settings for autumn",
     "Check the heating curve before the cold months. A lower flow temperature saves power; the heat pump uses more power when it gets colder.",
     "Wärmepumpe im Herbst einstellen",
     "Prüfen Sie die Heizkurve vor den kalten Monaten. Eine niedrige Vorlauftemperatur spart Strom; bei Kälte braucht die Wärmepumpe mehr Strom."),
    ("app_login", "I cannot log in to the app",
     "Use 'Forgot password' on the login screen. If the e-mail does not arrive, check your spam folder.",
     "Ich kann mich nicht in der App anmelden",
     "Nutzen Sie 'Passwort vergessen' auf dem Login-Bildschirm. Kommt keine E-Mail, prüfen Sie den Spam-Ordner."),
    ("moving_house", "Moving house with a solar contract",
     "Tell us your moving date early. Our contract team explains the options for your system and tariff.",
     "Umzug mit Solarvertrag",
     "Teilen Sie uns Ihr Umzugsdatum früh mit. Unser Vertragsteam erklärt die Möglichkeiten für Anlage und Tarif."),
    ("change_tariff", "Changing your tariff",
     "You can switch between the fixed and the dynamic tariff at the start of a month. Our contract team makes the change.",
     "Tarif wechseln",
     "Sie können zum Monatsanfang zwischen Festpreis und dynamischem Tarif wechseln. Unser Vertragsteam stellt um."),
    ("add_battery", "Adding a battery later",
     "Most systems can get a battery later. Our contract team checks your inverter and sends an offer.",
     "Speicher nachrüsten",
     "Die meisten Anlagen lassen sich mit einem Speicher nachrüsten. Unser Vertragsteam prüft den Wechselrichter und schickt ein Angebot."),
    ("error_codes", "Inverter error codes",
     "E101 means the inverter lost its internet connection. E205 and E312 need a technician. E330 or F401 with a shutdown: switch nothing on and call us at once.",
     "Fehlercodes des Wechselrichters",
     "E101 bedeutet, dass der Wechselrichter keine Internetverbindung hat. E205 und E312 brauchen einen Techniker. E330 oder F401 mit Abschaltung: nichts einschalten und sofort anrufen."),
    ("safety", "Burning smell, smoke or water near the battery",
     "Leave the room, do not touch the device and call the emergency line. A technician will contact you the same day.",
     "Brandgeruch, Rauch oder Wasser am Speicher",
     "Verlassen Sie den Raum, berühren Sie das Gerät nicht und rufen Sie die Notfallnummer an. Ein Techniker meldet sich am selben Tag."),
    ("bill_explained", "How your bill is calculated",
     "Your bill is consumption times the average price plus a monthly base fee. More heating or car charging raises the consumption.",
     "So wird Ihre Rechnung berechnet",
     "Ihre Rechnung ist Verbrauch mal Durchschnittspreis plus Grundgebühr. Mehr Heizen oder Laden erhöht den Verbrauch."),
    ("fixed_price_change", "Price changes in the fixed tariff",
     "Fixed prices can change with notice. Your bill shows the average price per kWh for each month.",
     "Preisänderungen im Festpreistarif",
     "Festpreise können sich mit Ankündigung ändern. Ihre Rechnung zeigt den Durchschnittspreis pro kWh für jeden Monat."),
    ("payment_methods", "Payment methods and direct debit",
     "We collect bills by direct debit. You can change your bank details in the customer portal.",
     "Zahlungsarten und Lastschrift",
     "Wir ziehen Rechnungen per Lastschrift ein. Ihre Bankdaten ändern Sie im Kundenportal."),
    ("cleaning_panels", "Do I need to clean my panels?",
     "Rain cleans most panels. Do not climb on the roof yourself.",
     "Muss ich meine Module reinigen?",
     "Regen reinigt die meisten Module. Steigen Sie nicht selbst auf das Dach."),
    ("battery_warranty", "Battery lifetime and warranty",
     "The battery keeps most of its capacity for many years. The warranty details are in your contract.",
     "Lebensdauer und Garantie des Speichers",
     "Der Speicher behält viele Jahre den Großteil seiner Kapazität. Die Garantie steht in Ihrem Vertrag."),
    ("power_outage", "What happens in a power cut?",
     "Without a backup box the system switches off in a power cut for safety. It starts again by itself when the grid is back.",
     "Was passiert bei einem Stromausfall?",
     "Ohne Notstrombox schaltet sich die Anlage bei Stromausfall aus Sicherheitsgründen ab. Sie startet von selbst, wenn das Netz zurück ist."),
    ("install_documents", "Documents we need for the installation",
     "We need the signed contract, a photo of the meter cabinet and the owner's consent. Upload them in the portal.",
     "Unterlagen für die Installation",
     "Wir brauchen den unterschriebenen Vertrag, ein Foto vom Zählerschrank und die Zustimmung des Eigentümers. Laden Sie sie im Portal hoch."),
    ("heat_pump_noise", "My heat pump is loud",
     "Heat pumps are louder when it is cold outside. A rattling sound is not normal; then our field team should check it.",
     "Meine Wärmepumpe ist laut",
     "Bei Kälte sind Wärmepumpen lauter. Ein Klappern ist nicht normal; dann sollte unser Außendienst nachsehen."),
    ("app_no_data", "The app shows no data",
     "Check that your router is on and the inverter has internet. Data usually comes back within a few hours.",
     "Die App zeigt keine Daten",
     "Prüfen Sie, ob der Router läuft und der Wechselrichter Internet hat. Die Daten kommen meist nach einigen Stunden zurück."),
    ("snow_panels", "Snow on the panels",
     "Snow slides off by itself after a few sunny hours. Never try to clear the roof yourself.",
     "Schnee auf den Modulen",
     "Schnee rutscht nach einigen Sonnenstunden von selbst ab. Räumen Sie das Dach nie selbst."),
]


def make_help_center() -> pd.DataFrame:
    """Return one row per article and language: article_id, topic, language, title, body."""
    rows = []
    for number, (topic, en_title, en_body, de_title, de_body) in enumerate(ARTICLES, start=1):
        article_id = f"HC-{number:02d}"
        rows.append({"article_id": article_id, "topic": topic, "language": "en",
                     "title": en_title, "body": en_body})
        rows.append({"article_id": article_id, "topic": topic, "language": "de",
                     "title": de_title, "body": de_body})
    return pd.DataFrame(rows)


def article_id_for_topic(topic: str) -> str:
    """Look up the article id (HC-xx) for a topic key."""
    for number, article in enumerate(ARTICLES, start=1):
        if article[0] == topic:
            return f"HC-{number:02d}"
    raise KeyError(topic)
