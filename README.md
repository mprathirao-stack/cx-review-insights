# CX Review Insights

[![CI](https://github.com/mprathirao-stack/cx-review-insights/actions/workflows/ci.yml/badge.svg)](https://github.com/mprathirao-stack/cx-review-insights/actions/workflows/ci.yml)
![Python 3.15](https://img.shields.io/badge/python-3.15-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

A customer-experience dashboard that turns hundreds of station reviews into a summary a manager can
read in a minute: sentiment, the themes behind it, what's getting worse, and the reviews that prove
it. Built for a CX or operations team at a retailer with many sites.

![The executive summary: 119 reviews in the last 90 days, average rating 2.86, 39% negative, the top themes in positive and negative reviews, and the trend against the previous period](docs/img/home.png)

> **The data is synthetic.** "Northgate Fuel" is a fictional retailer: 18 made-up stations in real
> London boroughs and 574 generated reviews. No real company's reviews are used.

## Why I built this

Operations teams at multi-site businesses get a steady stream of reviews, and nobody has time to
read them all. The useful questions are simple ("which sites have a toilet problem?", "what got
worse this quarter?") but answering them by hand means scrolling through hundreds of comments, and
the answer arrives without evidence an operations manager will act on.

This app answers those questions in seconds and always shows the reviews behind the answer. It
speaks to **technical program and product roles in data and analytics, customer experience and
operations**: turning unstructured feedback into metrics, trends and alerts that a business owner
can act on.

## What I decided

| Decision | Why | Trade-off |
| --- | --- | --- |
| **Rules a person can read, not a black box**: VADER for sentiment, a keyword list for themes | A CX lead can see why a review was tagged "toilets", and edit the list in one place (`THEME_KEYWORDS`). | Misses sarcasm and themes phrased in unexpected words. |
| **Every answer comes with evidence** | Managers act on a quoted review, not on a percentage. The chatbot and the station view both show the reviews behind each number. | More to read than a bare chart. |
| **Spikes compare a site with its own past**, not with other sites | A busy site always has more complaints; what matters is a sudden change. A spike is at least 3 negative reviews in 30 days and at least twice that site's usual rate. | A brand-new site has no history to compare against. |
| **A rule-based chatbot**, not an LLM | Answers are repeatable, free to run and can't invent a station or a number. | It only understands the question patterns it was written for, and says so when it doesn't. |
| **Time windows end at the latest review**, not today | The demo looks the same whenever it's opened. | A real deployment would use today's date. |

The full decision log is in [`docs/decisions.md`](docs/decisions.md).

## What it shows

1. **Executive summary:** review count, average rating, negative share, the top themes in positive
   and negative reviews, the change against the previous period, rising and falling themes, and
   stations with a sudden spike in complaints.
2. **Map explorer:** every station on a map of London, coloured by rating, with filters (time window,
   review count, rating, sentiment, area, borough) and a drill-down with each station's best and
   worst recent reviews.
3. **Chatbot:** questions in plain English, such as "Which stations have the most complaints about
   cleanliness?", answered with a ranked table and the reviews as evidence.

<img src="docs/img/map.png" alt="The map explorer: London stations coloured green, amber or red by average rating, with filters on the left" width="49%"> <img src="docs/img/chatbot.png" alt="The chatbot answering which stations have the most cleanliness complaints, with a table and four quoted reviews" width="49%">

## Results

- **On the synthetic data** (last 90 days): 119 reviews across 18 stations, average rating 2.86,
  39% negative; complaints in the window mention safety most (8), then EV charging (6). These describe
  made-up data, not a real business.
- **Quality:** 16 tests on the analysis logic (themes, sentiment, station metrics, period comparison,
  spike detection and the bundled data), with ruff lint and format and ty type checks, all run in CI
  on every push.

## Tech stack

Python 3.15 · Streamlit · pandas · pydeck (map) · VADER sentiment · uv · ruff · ty · pytest

## Run it in 60 seconds

Needs [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/mprathirao-stack/cx-review-insights && cd cx-review-insights
uv run streamlit run app/Home.py      # opens http://localhost:8501
```

`uv run pytest` runs the tests; `uv run ruff check && uv run ty check` runs lint and types.

## How it works

```
data/stations.csv ─┐
                   ├─▶ utils.enrich_reviews: themes (keyword list) + sentiment (VADER)
data/reviews.csv ──┘                │
                                    ├─▶ Home: summary, period comparison, spikes
                                    ├─▶ Map Explorer: per-station metrics, filters, evidence
                                    └─▶ Chatbot: match the question to a pattern, answer with evidence
```

- **[`app/utils.py`](app/utils.py)**: all the analysis. Theme tagging, sentiment labels, the
  overall and per-station metrics, the "this period vs the last" comparison and spike detection.
  Plain functions, tested in [`tests/test_utils.py`](tests/test_utils.py).
- **[`app/Home.py`](app/Home.py)**, **[`app/pages/`](app/pages/)**: the three pages. They load the
  data once, call `utils`, and lay out the results.
- **[`data/`](data/)**: the synthetic stations and reviews.

## Limitations and what's next

- Themes come from keywords, so "the loo was spotless" counts but "facilities were a disgrace"
  doesn't. Next: a small topic model, checked against the keyword list.
- The chatbot handles set question patterns. Next: an LLM that may only answer from the
  retrieved reviews and must quote them, keeping the evidence-first rule.
- Alerts: a weekly email listing new spikes, for the site's manager.

See [`docs/roadmap.md`](docs/roadmap.md).

## Docs

- [`docs/one-pager.md`](docs/one-pager.md): the problem, users, success measures and scope
- [`docs/decisions.md`](docs/decisions.md): the decision log
- [`docs/roadmap.md`](docs/roadmap.md): milestones
- [`docs/resume-and-linkedin.md`](docs/resume-and-linkedin.md): résumé bullet and LinkedIn blurb

## License

MIT. See [LICENSE](LICENSE).
