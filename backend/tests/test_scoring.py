
import polars as pl
import pytest

from app.analytics.scoring import (
    ScoringSettings,
    calculate_fantasy_points,
    STANDARD,
    HALF_PPR,
    FULL_PPR
)


@pytest.fixture
def sample_stats():
    """
    Create a fictional player performance for testing.
    """

    return pl.DataFrame({
        "passing_yards": [0],
        "passing_tds": [0],
        "passing_interceptions": [0],

        "rushing_yards": [85],
        "rushing_tds": [1],

        "receiving_yards": [40],
        "receiving_tds": [1],
        "receptions": [5],

        "rushing_fumbles_lost": [0],
        "receiving_fumbles_lost": [0],
        "sack_fumbles_lost": [0],

        "passing_2pt_conversions": [0],
        "rushing_2pt_conversions": [0],
        "receiving_2pt_conversions": [0],

        "special_teams_tds": [0]
    })


@pytest.mark.parametrize(
    "settings, expected",
    [
        (STANDARD, 24.5),
        (HALF_PPR, 27.0),
        (FULL_PPR, 29.5)
    ]
)
def test_scoring_formats(sample_stats, settings, expected):

    result = calculate_fantasy_points(
        sample_stats,
        settings
    )

    actual = result["calculated_fantasy_points"][0]

    assert actual == pytest.approx(expected)


def test_fumble_penalty(sample_stats):

    stats = sample_stats.with_columns(
        pl.lit(1).alias("rushing_fumbles_lost")
    )

    result = calculate_fantasy_points(stats, HALF_PPR)

    assert result["calculated_fantasy_points"][0] == pytest.approx(25.0)


def test_custom_scoring(sample_stats):

    settings = ScoringSettings(
        reception=2.0
    )

    result = calculate_fantasy_points(
        sample_stats,
        settings
    )

    assert result["calculated_fantasy_points"][0] == pytest.approx(34.5)


def test_missing_columns(sample_stats):

    stats = sample_stats.drop("rushing_yards")

    with pytest.raises(ValueError):
        calculate_fantasy_points(stats, HALF_PPR)