"""Tests for the analysis logic behind the dashboard: themes, sentiment, metrics, trends and spikes."""

import pandas as pd
import pytest
from utils import (
    compute_overall_summary,
    compute_station_metrics,
    detect_spikes,
    enrich_reviews,
    load_data,
    make_reviews_window,
    tag_themes,
    theme_deltas,
    vader_sentiment_label,
)


def reviews_frame(rows: list[tuple[str, str, int, str, str]]) -> pd.DataFrame:
    """Reviews as (review_id, station_id, rating, text, date), enriched with themes and sentiment."""
    df = pd.DataFrame(rows, columns=["review_id", "station_id", "rating", "review_text", "review_date"])
    df["review_date"] = pd.to_datetime(df["review_date"])
    return enrich_reviews(df)


def day(text: str) -> pd.Timestamp:
    """A date as a Timestamp (pandas types pd.Timestamp(...) as possibly NaT)."""
    ts = pd.Timestamp(text)
    assert isinstance(ts, pd.Timestamp)
    return ts


STATIONS = pd.DataFrame(
    {"station_id": ["s1", "s2", "s3"], "name": ["North", "South", "Quiet"], "borough": ["A", "B", "C"]}
)


class TestTagThemes:
    def test_finds_every_theme_mentioned(self) -> None:
        assert tag_themes("The toilets were filthy and the cashier was rude") == [
            "cleanliness",
            "staff",
            "toilets",
        ]

    def test_is_case_insensitive_and_counts_a_theme_once(self) -> None:
        assert tag_themes("CLEAN, clean, very clean") == ["cleanliness"]

    @pytest.mark.parametrize("text", ["", "   ", None, 4.5])
    def test_empty_or_missing_text_has_no_themes(self, text: object) -> None:
        assert tag_themes(text) == []  # ty: ignore[invalid-argument-type]


class TestSentiment:
    def test_labels_clear_praise_and_clear_complaints(self) -> None:
        assert vader_sentiment_label("Great station, friendly staff, would recommend!")[0] == "positive"
        assert (
            vader_sentiment_label("Terrible. Dirty toilets and a rude, unhelpful cashier.")[0] == "negative"
        )

    def test_flat_or_missing_text_is_neutral(self) -> None:
        assert vader_sentiment_label("Bought fuel.")[0] == "neutral"
        assert vader_sentiment_label("") == ("neutral", 0.0)


class TestSummaries:
    reviews = reviews_frame(
        [
            ("r1", "s1", 5, "Great service, really friendly staff!", "2024-06-01"),
            ("r2", "s1", 1, "Awful, filthy toilets and rude staff.", "2024-06-02"),
            ("r3", "s2", 4, "Lovely clean shop, would recommend.", "2024-06-03"),
        ]
    )

    def test_overall_summary_counts_and_averages(self) -> None:
        summary = compute_overall_summary(self.reviews)
        assert summary["reviews"] == 3
        assert summary["avg_rating"] == pytest.approx(10 / 3)
        assert (summary["pos"], summary["neu"], summary["neg"]) == (2, 0, 1)
        assert summary["neg_pct"] == pytest.approx(1 / 3)

    def test_overall_summary_of_nothing_is_zero_not_an_error(self) -> None:
        assert compute_overall_summary(self.reviews.iloc[0:0])["reviews"] == 0

    def test_station_metrics_include_stations_with_no_reviews(self) -> None:
        metrics = compute_station_metrics(STATIONS, self.reviews).set_index("station_id")
        assert metrics.loc["s1", "review_count"] == 2
        assert metrics.loc["s1", "neg_pct_display"] == "50%"
        assert metrics.loc["s3", "review_count"] == 0
        assert metrics.loc["s3", "avg_rating_display"] == "N/A"


class TestTrends:
    def test_theme_deltas_rank_the_biggest_increase_first(self) -> None:
        now = reviews_frame(
            [
                ("a", "s1", 1, "Dirty and slow queue", "2024-06-10"),
                ("b", "s1", 1, "Dirty floors", "2024-06-11"),
            ]
        )
        before = reviews_frame([("c", "s1", 2, "Slow queue again", "2024-05-01")])
        deltas = theme_deltas(now, before)
        assert deltas.iloc[0].to_dict() == {"theme": "cleanliness", "current": 2, "prior": 0, "delta": 2}
        assert deltas.set_index("theme").loc["queues", "delta"] == 0

    def test_window_and_prior_period_split_at_the_cutoff(self) -> None:
        reviews = reviews_frame(
            [
                ("old", "s1", 3, "Fine.", "2024-01-01"),
                ("prior", "s1", 3, "Fine.", "2024-04-15"),
                ("recent", "s1", 3, "Fine.", "2024-06-20"),
            ]
        )
        window, prior, cutoff, max_date = make_reviews_window(reviews, 90)
        assert max_date == pd.Timestamp("2024-06-20")
        assert cutoff == pd.Timestamp("2024-03-22")
        assert window["review_id"].tolist() == ["prior", "recent"]
        assert prior["review_id"].tolist() == ["old"]


class TestSpikes:
    @staticmethod
    def negative(review_id: str, station: str, date: str) -> tuple[str, str, int, str, str]:
        return (review_id, station, 1, "Awful, filthy toilets and terrible service.", date)

    def test_flags_a_station_whose_complaints_jump(self) -> None:
        # s1: 4 complaints in the last 30 days, 1 in the 180 before (a rate of 1/6 per 30 days).
        rows = [self.negative(f"n{i}", "s1", f"2024-06-{10 + i}") for i in range(4)]
        rows.append(self.negative("old", "s1", "2024-03-01"))
        spikes = detect_spikes(STATIONS, reviews_frame(rows), day("2024-06-30"))
        assert spikes["station_id"].tolist() == ["s1"]
        row = spikes.iloc[0]
        assert (row["spike_neg_count"], row["baseline_neg_count"]) == (4, 1)
        assert row["ratio"] == pytest.approx(24.0)
        assert row["top_theme"] in {"cleanliness", "toilets", "staff"}

    def test_ignores_too_few_complaints_and_steady_complaints(self) -> None:
        rows = [self.negative("a", "s1", "2024-06-20"), self.negative("b", "s1", "2024-06-21")]
        # s2: steady, 3 a month for seven months, so no jump.
        for month in range(1, 8):
            rows += [self.negative(f"s2-{month}-{d}", "s2", f"2024-{month:02d}-{d:02d}") for d in (3, 13, 23)]
        spikes = detect_spikes(STATIONS, reviews_frame(rows), day("2024-07-31"))
        assert spikes.empty


def test_the_bundled_data_is_the_fictional_retailer() -> None:
    stations, reviews = load_data()
    assert len(stations) == 18
    assert len(reviews) == 574
    assert set(reviews["station_id"]) <= set(stations["station_id"])
    assert stations["name"].str.startswith("Northgate ").all()
    assert reviews["rating"].between(1, 5).all()
