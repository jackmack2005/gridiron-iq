
import polars as pl
import pytest

from app.db.repositories.nfl_repository import (
    SCORING_COLUMNS
)

from app.services.ingestion_service import (
    prepare_season_data
)


@pytest.fixture
def sample_stats():

    return pl.DataFrame({

        "player_id": [
            "001", "001", "002", "003"
        ],

        "player_display_name": [
            "Player A",
            "Player A",
            "Player B",
            "Player C"
        ],

        "position": [
            "RB", "RB", "WR", "K"
        ],

        "season": [2025] * 4,

        "week": [1, 2, 1, 1],

        "season_type": ["REG"] * 4,

        "opponent_team": [
            "CHI", "GB", "MIN", "DET"
        ],

        **{
            column: [0] * 4
            for column in SCORING_COLUMNS
        }

    }).with_columns(

        pl.Series(
            "rushing_yards",
            [85, 110, 0, 0]
        ),

        pl.Series(
            "receptions",
            [4, 6, 8, 0]
        )
    )


def test_prepare_season_data(sample_stats):

    result = prepare_season_data(
        sample_stats,
        2025
    )

    assert result.season == 2025
    assert result.source_record_count == 4
    assert len(result.players) == 2
    assert len(result.weekly_records) == 3


def test_unsupported_positions_removed(
    sample_stats
):

    result = prepare_season_data(
        sample_stats,
        2025
    )

    assert all(
        record["position"] != "K"
        for record in result.weekly_records
    )


def test_postseason_records_removed(
    sample_stats
):

    stats = sample_stats.with_columns(

        pl.when(pl.col("week") == 2)
        .then(pl.lit("POST"))
        .otherwise(pl.col("season_type"))
        .alias("season_type")

    )

    result = prepare_season_data(
        stats,
        2025
    )

    assert len(result.weekly_records) == 2


def test_unique_players(sample_stats):

    result = prepare_season_data(
        sample_stats,
        2025
    )

    assert [
        player["player_id"]
        for player in result.players
    ] == ["001", "002"]


def test_latest_player_identity(sample_stats):

    stats = sample_stats.with_columns(

        pl.when(
            (pl.col("player_id") == "001")
            & (pl.col("week") == 2)
        )
        .then(pl.lit("Updated Player A"))
        .otherwise(pl.col("player_display_name"))
        .alias("player_display_name")

    )

    result = prepare_season_data(
        stats,
        2025
    )

    assert (
        result.players[0]["player_name"]
        == "Updated Player A"
    )


def test_missing_scoring_values(sample_stats):

    stats = sample_stats.with_columns(

        pl.lit(None).alias("passing_yards")

    )

    result = prepare_season_data(
        stats,
        2025
    )

    assert all(
        record["passing_yards"] == 0
        for record in result.weekly_records
    )


def test_nullable_opponent_team(sample_stats):

    stats = sample_stats.with_columns(

        pl.lit(None).alias("opponent_team")

    )

    result = prepare_season_data(
        stats,
        2025
    )

    assert all(
        record["opponent_team"] is None
        for record in result.weekly_records
    )


def test_missing_required_column(
    sample_stats
):

    stats = sample_stats.drop("rushing_yards")

    with pytest.raises(
        ValueError,
        match="Missing required columns"
    ):

        prepare_season_data(stats, 2025)


def test_missing_player_id(sample_stats):

    stats = sample_stats.with_columns(

        pl.lit(None).alias("player_id")

    )

    with pytest.raises(
        ValueError,
        match="Missing identity values"
    ):

        prepare_season_data(stats, 2025)


def test_missing_player_name(sample_stats):

    stats = sample_stats.with_columns(

        pl.lit(None).alias(
            "player_display_name"
        )

    )

    with pytest.raises(
        ValueError,
        match="Missing identity values"
    ):

        prepare_season_data(stats, 2025)


def test_empty_player_id(sample_stats):

    stats = sample_stats.with_columns(

        pl.lit("").alias("player_id")

    )

    with pytest.raises(
        ValueError,
        match="Empty identity values"
    ):

        prepare_season_data(stats, 2025)


def test_duplicate_weekly_keys(sample_stats):

    stats = pl.concat([
        sample_stats,
        sample_stats.head(1)
    ])

    with pytest.raises(
        ValueError,
        match="duplicate weekly keys"
    ):

        prepare_season_data(stats, 2025)


def test_unexpected_season(sample_stats):

    stats = sample_stats.with_columns(

        pl.lit(2024).alias("season")

    )

    with pytest.raises(
        ValueError,
        match="unexpected seasons"
    ):

        prepare_season_data(stats, 2025)


@pytest.mark.parametrize(
    "week",
    [0, 19, -1]
)
def test_invalid_week(
    sample_stats,
    week
):

    stats = sample_stats.with_columns(

        pl.lit(week).alias("week")

    )

    with pytest.raises(
        ValueError,
        match="invalid week numbers"
    ):

        prepare_season_data(stats, 2025)


def test_empty_dataset(sample_stats):

    with pytest.raises(
        ValueError,
        match="No supported regular-season"
    ):

        prepare_season_data(
            sample_stats.head(0),
            2025
        )


def test_invalid_season(sample_stats):

    with pytest.raises(
        ValueError,
        match="1999 or later"
    ):

        prepare_season_data(
            sample_stats,
            1900
        )


def test_non_integer_scoring_data(
    sample_stats
):

    stats = sample_stats.with_columns(

        pl.lit(1.5).alias("rushing_yards")

    )

    with pytest.raises(
        ValueError,
        match="Expected integer statistics"
    ):

        prepare_season_data(stats, 2025)


def test_negative_yardage_preserved(
    sample_stats
):

    stats = sample_stats.with_columns(

        pl.lit(-5).alias("rushing_yards")

    )

    result = prepare_season_data(
        stats,
        2025
    )

    assert all(
        record["rushing_yards"] == -5
        for record in result.weekly_records
    )
