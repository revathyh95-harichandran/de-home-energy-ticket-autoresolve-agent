"""English ticket templates: (subject, body) pairs per intent. {when} is a vague time phrase."""

EN = {
    "installation_date": [
        ("When is my installation?", "Hi, I signed months ago and still have no date. When will you install my system?"),
        ("installation date??", "When are your guys coming to put the panels on my roof? nobody told me anything {when}"),
        ("Status of my order", "Could you tell me where my solar project stands and when the installers will come?"),
        ("Waiting for install", "We are waiting for the installation. Is there a date yet? We need to plan to be at home."),
        ("question", "hello, any news about my solar system? when is the instalation planned"),
    ],
    "battery_zero": [
        ("Battery shows 0 %", "My battery has been at 0 % {when}. Is it broken?"),
        ("battery empty", "the app says battery 0% every morning, is something wrong with the storage?"),
        ("Storage not charging?", "My home battery seems to stay empty, it never charges properly anymore. Please check."),
        ("Battery problem", "Since {when} my battery is always at zero percent. what is going on"),
        ("0% battery", "Battery at 0 percent the whole day, I thought it should be full by noon?"),
    ],
    "bill_higher": [
        ("Bill much higher", "My last bill is way higher than before. Why? I did not change anything."),
        ("Why is my invoice so high", "The invoice for last month is a lot more than usual, please explain."),
        ("bill question", "my electricity bill went up a lot, can you explain what happened?"),
        ("Higher costs", "I was charged much more this month. Is the price higher or did I use more?"),
        ("Invoice", "Hello, the amount on my latest invoice looks too high to me. Can you check it?"),
    ],
    "feed_in_missing": [
        ("Feed-in payment missing", "I have not received my feed-in payment for last month. When will it come?"),
        ("Where is my money for the solar power?", "No payment for the power I sent to the grid {when}. Please check."),
        ("feed in tariff not paid", "feed in money still not on my account, what is the status"),
        ("Export payment", "When do you pay for the electricity I exported? I can't see the last payment."),
    ],
    "meter_reading": [
        ("Meter reading", "Here is my meter reading: {reading} kWh, meter {meter}, read today."),
        ("my reading", "reading of my meter {meter} is {reading}. please update"),
        ("Zählerstand / meter reading", "Please note my current meter reading {reading} for meter {meter}."),
    ],
    "contract_change": {
        "moving_house": [("Moving house", "We are moving {when}. What happens with my contract and the solar system?")],
        "change_tariff": [("Change tariff", "I would like to switch from the fixed price to the dynamic tariff, please.")],
        "add_battery": [("Add a battery", "Can I add a battery to my existing solar system? Please send me an offer.")],
    },
    "product_question": {
        "dynamic_tariff": [("Dynamic tariff", "How does the dynamic tariff work exactly? When is power cheap?")],
        "wallbox_solar": [("Wallbox charges slowly", "My car charges very slowly in solar mode. Is that normal?")],
        "heat_pump_settings": [("Heat pump settings", "How should I set my heat pump now that it is getting colder?")],
        "app_login": [("Cannot log in", "I can't log in to the app anymore, password not accepted.")],
        "cleaning_panels": [("Clean panels?", "Do I need to clean my solar panels? They look dusty.")],
        "battery_warranty": [("Battery lifetime", "How long will my battery last and what does the warranty cover?")],
        "power_outage": [("Power cut", "During the power cut yesterday my solar system was off. Why?")],
        "snow_panels": [("Snow", "What should I do if there is snow on my panels?")],
    },
    "cancellation_legal": [
        ("Cancel my contract", "I want to cancel my contract. Your service is terrible."),
        ("Formal complaint", "This is a formal complaint. I will contact my lawyer if this is not solved."),
        ("Cancellation", "Please confirm the cancellation of my contract as of next month."),
        ("Consumer protection", "I am going to the consumer protection agency about how you treat customers."),
    ],
    "safety": [
        ("URGENT burning smell", "There is a burning smell coming from the inverter in the basement!"),
        ("sparks from battery", "I saw sparks at the battery cabinet, what should I do?"),
        ("Water near battery", "There is water on the floor right under the battery, it is leaking from somewhere."),
        ("Error E330 shutdown", "The battery shows error E330 and the whole system shut down."),
        ("smoke", "Some smoke came out of the wallbox when I plugged in the car."),
        ("F401", "Inverter shows F401 and switched off, the display is flashing red."),
    ],
}

WHEN_EN = ["for a few days", "since last week", "since Monday", "for about two weeks", "recently", "since the weekend"]
ANGRY_EN = ["This is unacceptable!!! I have asked three times already.", "I am really fed up with this, unacceptable service."]
SECOND_Q_EN = ["Also, how does the dynamic tariff work?", "And one more thing: can I add a wallbox later?",
               "Btw, is it normal that the panels are dusty?"]
