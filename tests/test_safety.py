"""The safety rule must catch danger words in English and German, and nothing else."""

from resolver.safety import escalation_hits, safety_hits


def test_safety_words_en_de():
    """Typical danger reports are caught in both languages."""
    for text in ["Aus dem Keller kommt Brandgeruch!", "I saw sparks at the battery", "Funken am Speicher",
                 "There is water under the battery", "Ich habe einen Stromschlag bekommen", "smoke from the wallbox"]:
        assert safety_hits(text), text


def test_shutdown_error_codes():
    """Shutdown codes E330 and F401 count as safety; normal device codes do not."""
    assert safety_hits("Display shows F401 and switched off")
    assert safety_hits("Fehler e330")
    assert not safety_hits("App shows E101")


def test_no_false_alarm_inside_longer_words():
    """'Rauch' inside 'Stromverbrauch' is not smoke."""
    assert not safety_hits("Mein Stromverbrauch ist gestiegen")


def test_escalation_words():
    """Cancellation, lawyers and strong anger are caught."""
    assert escalation_hits("Hiermit kündige ich meinen Vertrag")
    assert escalation_hits("I will contact my lawyer")
    assert escalation_hits("This is unacceptable!!!")
    assert not escalation_hits("When is my installation?")
