
import polars as pl
import pytest

from app.analytics.player_rankings import (
    build_player_analytics,
    rank_players,
    compare_players
)


@pytest.fixture
def sample_stats():

    return pl.DataFrame({
        "player_id": (
            ["001"] * 3
            + ["002"] * 3
            + ["003"] * 3
            + ["004"]
            + ["005"] * 3
        ),

        "player_display_name": (
            ["Player A"] * 3
            + ["Player B"] * 3
            + ["Player C"] * 3
            + ["Player D"]
            + ["Player E"] * 3
        ),

        "position": (
            ["RB"] * 6
            + ["WR"] * 3
            + ["RB"]
            + ["K"] * 3
        ),

        "season": [2025] * 13,

        "week": [
            1, 2, 3,
            1, 2, 3,
            1, 2, 3,
            1,
            1, 2, 3
        ],

        "calculated_fantasy_points": [
            10.0, 20.0, 30.0,
            18.0, 18.0, 18.0,
            15.0, 25.0, 20.0,
            40.0,
            10.0, 12.0, 14.0
        ]
    })


@pytest.fixture
def analytics(sample_stats):

    return build_player_analytics(sample_stats)


def test_build_player_analytics(analytics):

    assert analytics.height == 4
    assert analytics["player_id"].n_unique() == 4


def test_aggregated_metrics(analytics):

    player = analytics.filter(
        pl.col("player_id") == "001"
    )

    assert player["games_recorded"][0] == 3
    assert player["total_points"][0] == pytest.approx(60)
    assert player["points_per_game"][0] == pytest.approx(20)


def test_unsupported_positions_excluded(analytics):

    assert "K" not in analytics["position"].to_list()


def test_position_filter(analytics):

    rankings = rank_players(
        analytics,
        position="rb",
        min_games=1
    )

    assert rankings.height == 3
    assert rankings["position"].unique().to_list() == ["RB"]


def test_minimum_games_filter(analytics):

    rankings = rank_players(
        analytics,
        position="RB",
        min_games=3
    )

    assert rankings.height == 2
    assert "004" not in rankings["player_id"].to_list()


def test_points_per_game_rankings(analytics):

    rankings = rank_players(
        analytics,
        position="RB",
        min_games=3,
        sort_by="points_per_game"
    )

    assert rankings["player_id"].to_list() == [
        "001", "002"
    ]

    assert rankings["rank"].to_list() == [1, 2]


def test_consistency_rankings(analytics):

    rankings = rank_players(
        analytics,
        position="RB",
        min_games=3,
        sort_by="consistency_score"
    )

    assert rankings["player_id"].to_list() == [
        "002", "001"
    ]


def test_lower_is_better_rankings(analytics):

    rankings = rank_players(
        analytics,
        position="RB",
        min_games=3,
        sort_by="standard_deviation"
    )

    assert rankings["player_id"].to_list() == [
        "002", "001"
    ]


def test_sort_direction_override(analytics):

    rankings = rank_players(
        analytics,
        position="RB",
        min_games=3,
        sort_by="points_per_game",
        descending=False
    )

    assert rankings["player_id"].to_list() == [
        "002", "001"
    ]


def test_leaderboard_limit(analytics):

    rankings = rank_players(
        analytics,
        min_games=1,
        limit=1
    )

    assert rankings.height == 1
    assert rankings["player_id"][0] == "004"


def test_deterministic_ties(analytics):

    rankings = rank_players(
        analytics,
        min_games=3,
        sort_by="points_per_game"
    )

    assert rankings["player_id"].to_list() == [
        "001", "003", "002"
    ]


def test_empty_rankings(analytics):

    rankings = rank_players(
        analytics,
        min_games=100
    )

    assert rankings.is_empty()
    assert "rank" in rankings.columns


def test_invalid_ranking_metric(analytics):

    with pytest.raises(ValueError):
        rank_players(
            analytics,
            sort_by="invalid_metric"
        )


def test_invalid_position(analytics):

    with pytest.raises(ValueError):
        rank_players(
            analytics,
            position="K"
        )


@pytest.mark.parametrize(
    "options",
    [
        {"min_games": 0},
        {"limit": 0}
    ]
)
def test_invalid_ranking_options(analytics, options):

    with pytest.raises(ValueError):
        rank_players(analytics, **options)


def test_compare_players(analytics):

    comparison = compare_players(
        analytics,
        ["002", "001"]
    )

    assert comparison.height == 2

    assert comparison["player_id"].to_list() == [
        "002", "001"
    ]


def test_compare_duplicate_ids(analytics):

    comparison = compare_players(
        analytics,
        ["001", "002", "001"]
    )

    assert comparison.height == 2


def test_compare_missing_player(analytics):

    with pytest.raises(ValueError):
        compare_players(
            analytics,
            ["001", "999"]
        )


def test_compare_insufficient_players(analytics):

    with pytest.raises(ValueError):
        compare_players(
            analytics,
            ["001"]
        )


def test_multiple_seasons(sample_stats):

    stats = sample_stats.with_columns(
        pl.when(pl.col("week") == 1)
        .then(2024)
        .otherwise(2025)
        .alias("season")
    )

    with pytest.raises(ValueError):
        build_player_analytics(stats)


def test_missing_columns(sample_stats):

    stats = sample_stats.drop("player_id")

    with pytest.raises(ValueError):
        build_player_analytics(stats)


def test_empty_analytics(sample_stats):

    stats = sample_stats.head(0)

    analytics = build_player_analytics(stats)

    assert analytics.is_empty()
    assert "points_per_game" in analytics.columns


def test_undefined_ranking_metrics(analytics):

    analytics = analytics.with_columns(
        pl.when(pl.col("player_id") == "001")
        .then(None)
        .otherwise(pl.col("consistency_score"))
        .alias("consistency_score")
    )

    rankings = rank_players(
        analytics,
        min_games=1,
        sort_by="consistency_score"
    )

    assert "001" not in rankings["player_id"].to_list()