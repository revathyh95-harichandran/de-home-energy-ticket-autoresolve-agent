"""German ticket templates: (subject, body) pairs per intent. {when} is a vague time phrase."""

DE = {
    "installation_date": [
        ("Wann ist meine Installation?", "Hallo, ich habe vor Monaten unterschrieben und noch keinen Termin. Wann wird installiert?"),
        ("Installationstermin", "Wann kommen Ihre Monteure für die PV-Anlage? Ich habe {when} nichts mehr gehört."),
        ("Stand meiner Bestellung", "Können Sie mir sagen, wie weit mein Solarprojekt ist und wann der Termin ist?"),
        ("Termin??", "wann wird endlich montiert? wir müssen planen, wann wir zuhause sind"),
        ("Frage zur Montage", "Gibt es schon einen Montagetermin für unsere Anlage?"),
    ],
    "battery_zero": [
        ("Speicher zeigt 0 %", "Mein Speicher steht {when} auf 0 %. Ist er kaputt?"),
        ("Batterie leer", "die App zeigt jeden Morgen Batterie 0%, stimmt mit dem Speicher was nicht?"),
        ("Akku lädt nicht", "Mein Akku bleibt immer leer und lädt nicht mehr richtig. Bitte prüfen."),
        ("Problem Speicher", "Seit {when} ist der Speicher immer bei null Prozent. Was ist da los"),
        ("my battery ist leer", "Hallo, my battery ist den ganzen Tag bei 0 Prozent, sollte der nicht mittags voll sein?"),
    ],
    "bill_higher": [
        ("Rechnung viel höher", "Meine letzte Rechnung ist viel höher als sonst. Warum? Ich habe nichts geändert."),
        ("Warum ist die Rechnung so hoch", "Die Abrechnung für den letzten Monat ist deutlich teurer, bitte erklären Sie das."),
        ("Frage zur Rechnung", "meine stromrechnung ist stark gestiegen, können sie mir sagen warum?"),
        ("Höhere Kosten", "Diesen Monat wurde viel mehr abgebucht. Ist der Preis gestiegen oder der Verbrauch?"),
        ("Abrechnung", "Guten Tag, der Betrag auf meiner letzten Rechnung kommt mir zu hoch vor. Bitte prüfen."),
    ],
    "feed_in_missing": [
        ("Einspeisevergütung fehlt", "Ich habe meine Einspeisevergütung für den letzten Monat nicht bekommen. Wann kommt sie?"),
        ("Wo bleibt mein Geld für den Solarstrom?", "Für den eingespeisten Strom kam {when} keine Zahlung. Bitte prüfen."),
        ("Vergütung nicht bezahlt", "einspeisevergütung immer noch nicht auf dem konto, was ist der stand"),
        ("Einspeisung", "Wann zahlen Sie für den Strom, den ich ins Netz einspeise? Die letzte Zahlung fehlt."),
    ],
    "meter_reading": [
        ("Zählerstand", "Hier mein Zählerstand: {reading} kWh, Zähler {meter}, heute abgelesen."),
        ("Ablesung", "zählerstand von zähler {meter} ist {reading}. bitte eintragen"),
        ("Zählerstand melden", "Bitte notieren Sie meinen aktuellen Zählerstand {reading} für Zähler {meter}."),
    ],
    "contract_change": {
        "moving_house": [("Umzug", "Wir ziehen {when} um. Was passiert mit meinem Vertrag und der Anlage?")],
        "change_tariff": [("Tarifwechsel", "Ich möchte vom Festpreis in den dynamischen Tarif wechseln.")],
        "add_battery": [("Speicher nachrüsten", "Kann ich zu meiner Anlage einen Speicher nachrüsten? Bitte schicken Sie ein Angebot.")],
    },
    "product_question": {
        "dynamic_tariff": [("Dynamischer Tarif", "Wie funktioniert der dynamische Tarif genau? Wann ist Strom günstig?")],
        "wallbox_solar": [("Wallbox lädt langsam", "Mein Auto lädt im Solarmodus sehr langsam. Ist das normal?")],
        "heat_pump_settings": [("Wärmepumpe einstellen", "Wie stelle ich die Wärmepumpe ein, jetzt wo es kälter wird?")],
        "app_login": [("Login geht nicht", "Ich komme nicht mehr in die App, das Passwort wird nicht akzeptiert.")],
        "cleaning_panels": [("Module reinigen?", "Muss ich meine Solarmodule reinigen? Sie sehen staubig aus.")],
        "battery_warranty": [("Lebensdauer Speicher", "Wie lange hält mein Speicher und was deckt die Garantie ab?")],
        "power_outage": [("Stromausfall", "Beim Stromausfall gestern war meine Anlage aus. Warum?")],
        "snow_panels": [("Schnee", "Was mache ich, wenn Schnee auf den Modulen liegt?")],
    },
    "cancellation_legal": [
        ("Kündigung", "Hiermit kündige ich meinen Vertrag. Ihr Service ist eine Katastrophe."),
        ("Beschwerde", "Das ist eine offizielle Beschwerde. Wenn das nicht gelöst wird, geht es an meinen Anwalt."),
        ("Vertrag kündigen", "Bitte bestätigen Sie die Kündigung meines Vertrags zum nächsten Monat."),
        ("Verbraucherzentrale", "Ich wende mich an die Verbraucherzentrale, so geht man nicht mit Kunden um."),
    ],
    "safety": [
        ("DRINGEND Brandgeruch", "Aus dem Wechselrichter im Keller kommt Brandgeruch!"),
        ("Funken am Speicher", "Ich habe Funken am Batterieschrank gesehen, was soll ich tun?"),
        ("Wasser am Speicher", "Unter dem Speicher steht Wasser auf dem Boden, irgendwo tropft es."),
        ("Fehler E330 Abschaltung", "Der Speicher zeigt Fehler E330 und die ganze Anlage hat abgeschaltet."),
        ("Stromschlag", "Ich habe an der Wallbox einen Stromschlag bekommen!"),
        ("F401", "Wechselrichter zeigt F401 und hat sich abgeschaltet, das Display blinkt rot."),
    ],
}

WHEN_DE = ["seit ein paar Tagen", "seit letzter Woche", "seit Montag", "seit etwa zwei Wochen", "in letzter Zeit", "seit dem Wochenende"]
ANGRY_DE = ["Das ist eine Frechheit!!! Ich frage jetzt zum dritten Mal.", "Ich bin wirklich sauer, unverschämter Service."]
SECOND_Q_DE = ["Außerdem: Wie funktioniert der dynamische Tarif?", "Und noch was: Kann ich später eine Wallbox dazu bekommen?",
               "Übrigens, ist es normal, dass die Module staubig sind?"]
