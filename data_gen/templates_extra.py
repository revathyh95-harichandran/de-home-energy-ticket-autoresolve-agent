"""More varied wording, closer to how people really write. Many lines avoid the obvious keywords."""

EXTRA_EN = {
    "installation_date": [
        ("Any update?", "Any update on our solar order? We have been waiting {when} and nobody has called."),
        ("Roof job", "When are you coming to do the roof job? We need to know if we must take a day off."),
        ("Planning", "Hi team, can you give me a rough idea of when the panels go up? Thanks"),
        ("still waiting", "Paid the deposit ages ago, still no date for mounting the system. When??"),
    ],
    "battery_zero": [
        ("No charge stored", "The app shows no charge stored at all, the house runs on grid power all the time."),
        ("Home storage flat", "my home storage is flat every single morning {when}"),
        ("SoC 0", "SoC stays at 0 and never goes up during the day. Normal or defect?"),
        ("Nothing in the storage", "Nothing is ever left in the storage unit. Should I worry?"),
    ],
    "bill_higher": [
        ("Statement", "Why do I pay so much more this month? Your statement makes no sense to me."),
        ("Payment way up", "The direct debit this month is much bigger than usual. What happened?"),
        ("Price?", "Did you raise prices? I am paying a lot more than in summer."),
        ("Monthly amount", "The monthly amount you took is way above what I expected."),
    ],
    "feed_in_missing": [
        ("Money for my solar exports", "I still have not received the money for the power I sold to the grid."),
        ("Grid payment", "When do I get paid for the electricity my panels send out? Nothing came {when}."),
        ("Payout", "Payout for last month is missing on my bank account."),
    ],
}

EXTRA_DE = {
    "installation_date": [
        ("Wie ist der Stand?", "Wie ist der Stand bei unserem Solardach? Wir warten {when} und hören nichts."),
        ("Dacharbeiten", "Wann kommen Sie für die Arbeiten am Dach? Wir müssen Urlaub nehmen."),
        ("Planung", "Hallo, können Sie grob sagen, wann die Module aufs Dach kommen? Danke"),
        ("immer noch nichts", "Anzahlung längst bezahlt und immer noch kein Datum für den Aufbau. Wann??"),
    ],
    "battery_zero": [
        ("Ladestand", "Der Ladestand bleibt bei null, das Haus zieht nur Netzstrom."),
        ("Heimspeicher leer", "unser heimspeicher ist {when} jeden morgen komplett leer"),
        ("SoC 0", "SoC bleibt bei 0 und steigt tagsüber nicht. Normal oder defekt?"),
        ("Nichts gespeichert", "Es wird gar nichts gespeichert, die Anzeige steht immer auf leer."),
    ],
    "bill_higher": [
        ("Abschlag zu hoch", "Warum zahle ich diesen Monat so viel mehr? Der Betrag ist viel zu hoch."),
        ("Lastschrift", "Die Lastschrift diesen Monat ist viel größer als sonst. Was ist passiert?"),
        ("Preise erhöht?", "Haben Sie die Preise erhöht? Ich zahle viel mehr als im Sommer."),
        ("Monatsbetrag", "Der abgebuchte Monatsbetrag liegt weit über dem, was ich erwartet habe."),
    ],
    "feed_in_missing": [
        ("Geld für meinen Solarstrom", "Ich habe das Geld für den ins Netz gelieferten Strom noch nicht bekommen."),
        ("Auszahlung", "Wann bekomme ich die Auszahlung für meinen Netzstrom? {when} kam nichts."),
        ("Gutschrift fehlt", "Die Gutschrift für den letzten Monat fehlt auf meinem Konto."),
    ],
}
