
import math

import polars as pl
import pytest

from app.analytics.player_metrics import (
    calculate_player_metrics
)


@pytest.fixture
def sample_stats():

    return pl.DataFrame({
        "week": [1, 2, 3, 4, 5],
        "calculated_fantasy_points": [
            10.0, 20.0, 15.0, 25.0, 5.0
        ]
    })


def test_basic_metrics(sample_stats):

    metrics = calculate_player_metrics(sample_stats)

    assert metrics.games_recorded == 5
    assert metrics.total_points == pytest.approx(75.0)
    assert metrics.points_per_game == pytest.approx(15.0)
    assert metrics.median_points == pytest.approx(15.0)
    assert metrics.highest_score == pytest.approx(25.0)
    assert metrics.lowest_score == pytest.approx(5.0)


def test_recent_performance(sample_stats):

    metrics = calculate_player_metrics(sample_stats)

    assert metrics.last_3_average == pytest.approx(15.0)
    assert metrics.last_5_average == pytest.approx(15.0)
    assert metrics.performance_trend == pytest.approx(0.0)


def test_standard_deviation(sample_stats):

    metrics = calculate_player_metrics(sample_stats)

    assert metrics.standard_deviation == pytest.approx(
        math.sqrt(50)
    )


def test_coefficient_of_variation(sample_stats):

    metrics = calculate_player_metrics(sample_stats)

    expected = math.sqrt(50) / 15

    assert metrics.coefficient_of_variation == pytest.approx(
        expected
    )


def test_floor_and_ceiling(sample_stats):

    metrics = calculate_player_metrics(sample_stats)

    assert metrics.floor == pytest.approx(9.0)
    assert metrics.ceiling == pytest.approx(21.0)


def test_boom_and_bust_rates(sample_stats):

    metrics = calculate_player_metrics(sample_stats)

    assert metrics.boom_rate == pytest.approx(40.0)
    assert metrics.bust_rate == pytest.approx(20.0)


def test_custom_thresholds(sample_stats):

    metrics = calculate_player_metrics(
        sample_stats,
        boom_threshold=25.0,
        bust_threshold=10.0
    )

    assert metrics.boom_rate == pytest.approx(20.0)
    assert metrics.bust_rate == pytest.approx(40.0)


def test_consistency_score(sample_stats):

    metrics = calculate_player_metrics(sample_stats)

    expected = 100 / (1 + math.sqrt(50) / 15)

    assert metrics.consistency_score == pytest.approx(
        expected
    )


def test_chronological_order():

    stats = pl.DataFrame({
        "week": [5, 1, 4, 2, 3],
        "calculated_fantasy_points": [
            50.0, 10.0, 40.0, 20.0, 30.0
        ]
    })

    metrics = calculate_player_metrics(stats)

    assert metrics.last_3_average == pytest.approx(40.0)
    assert metrics.performance_trend == pytest.approx(
        100 / 3
    )


def test_consistent_player():

    stats = pl.DataFrame({
        "week": [1, 2, 3],
        "calculated_fantasy_points": [15.0, 15.0, 15.0]
    })

    metrics = calculate_player_metrics(stats)

    assert metrics.standard_deviation == 0
    assert metrics.consistency_score == 100


def test_single_game():

    stats = pl.DataFrame({
        "week": [1],
        "calculated_fantasy_points": [18.0]
    })

    metrics = calculate_player_metrics(stats)

    assert metrics.games_recorded == 1
    assert metrics.last_3_average == pytest.approx(18.0)
    assert metrics.last_5_average == pytest.approx(18.0)
    assert metrics.standard_deviation == 0


@pytest.mark.parametrize(
    "scores",
    [
        [0.0, 0.0],
        [-5.0, -3.0]
    ]
)
def test_nonpositive_average(scores):

    stats = pl.DataFrame({
        "week": [1, 2],
        "calculated_fantasy_points": scores
    })

    metrics = calculate_player_metrics(stats)

    assert metrics.coefficient_of_variation is None
    assert metrics.consistency_score is None
    assert metrics.performance_trend is None


def test_missing_values():

    stats = pl.DataFrame({
        "week": [1, 2, 3],
        "calculated_fantasy_points": [10.0, None, 20.0]
    })

    metrics = calculate_player_metrics(stats)

    assert metrics.games_recorded == 2
    assert metrics.points_per_game == pytest.approx(15.0)


def test_empty_dataset(sample_stats):

    stats = sample_stats.head(0)

    with pytest.raises(ValueError):
        calculate_player_metrics(stats)


def test_missing_columns(sample_stats):

    stats = sample_stats.drop(
        "calculated_fantasy_points"
    )

    with pytest.raises(ValueError):
        calculate_player_metrics(stats)


def test_invalid_thresholds(sample_stats):

    with pytest.raises(ValueError):
        calculate_player_metrics(
            sample_stats,
            boom_threshold=5.0,
            bust_threshold=10.0
        )


def test_nonfinite_points():

    stats = pl.DataFrame({
        "week": [1, 2],
        "calculated_fantasy_points": [
            10.0, float("nan")
        ]
    })

    with pytest.raises(ValueError):
        calculate_player_metrics(stats)