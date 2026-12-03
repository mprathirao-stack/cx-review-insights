# Decision log

**D1. Readable rules over a black box.** Sentiment uses VADER, a published rule-based model for
short text; themes use a keyword list in one place (`THEME_KEYWORDS`). A CX lead can see why a
review was tagged and change the list without a data scientist. Trade-off: sarcasm and unusual
wording are missed.

**D2. Evidence with every answer.** The station view and the chatbot always show the reviews behind
a number. Operations teams act on a quoted complaint far more readily than on a percentage.
Trade-off: more to read.

**D3. Spikes against a site's own history.** A station is flagged when it has at least 3 negative
reviews in the last 30 days and at least twice its usual rate over the 180 days before. Comparing a
site with itself avoids flagging busy sites just for being busy. Trade-off: new sites have no
baseline.

**D4. A rule-based chatbot.** Questions are matched to known patterns (a theme, a station, a trend,
best or worst rated). Answers are repeatable, free and can't invent a station or a number; when a
question doesn't match, it says so and shows the overall picture. Trade-off: it only understands
what it was written for.

**D5. Time windows end at the latest review.** The demo looks the same whenever it's opened.
Trade-off: a real deployment would count back from today.

**D6. Synthetic data for a fictional retailer.** The first version was named after a real fuel
brand; it now uses a made-up one ("Northgate Fuel") so no one could mistake generated reviews for
real ones. Station areas are real London boroughs so the map is believable.

**D7. Modern, reproducible Python.** uv manages Python 3.15 and the locked dependencies, ruff lints
and formats, ty checks types, pytest tests the analysis, and CI runs all four. Sentiment moved from
NLTK, which downloaded its word list at startup, to the `vaderSentiment` package (MIT), which ships
it. Trade-off: that package was last released in 2020; if a future Python breaks it, the same model
is available through NLTK again.
