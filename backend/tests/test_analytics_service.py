
import polars as pl
import pytest

from app.schemas.analytics import ScoringFormat

from app.services.analytics_service import (
    AnalyticsService,
    SeasonDataUnavailableError
)


@pytest.fixture
def sample_stats():

    return pl.DataFrame({

        "player_id": ["001", "001", "001"],

        "player_display_name": [
            "Player A",
            "Player A",
            "Player A"
        ],

        "position": ["RB"] * 3,
        "season": [2025] * 3,
        "season_type": ["REG"] * 3,
        "week": [1, 2, 3],
        "opponent_team": ["CHI", "GB", "MIN"],

        "passing_yards": [0] * 3,
        "passing_tds": [0] * 3,
        "passing_interceptions": [0] * 3,

        "rushing_yards": [100, 200, 300],
        "rushing_tds": [0] * 3,

        "receiving_yards": [0] * 3,
        "receiving_tds": [0] * 3,
        "receptions": [4] * 3,

        "rushing_fumbles_lost": [0] * 3,
        "receiving_fumbles_lost": [0] * 3,
        "sack_fumbles_lost": [0] * 3,

        "passing_2pt_conversions": [0] * 3,
        "rushing_2pt_conversions": [0] * 3,
        "receiving_2pt_conversions": [0] * 3,

        "special_teams_tds": [0] * 3
    })


@pytest.fixture
def service_and_calls(sample_stats):

    calls = []

    def loader(season):

        calls.append(season)

        return sample_stats.with_columns(
            pl.lit(season).alias("season")
        )

    service = AnalyticsService(
        data_loader=loader
    )

    return service, calls


def test_raw_data_cached(service_and_calls):

    service, calls = service_and_calls

    service.get_raw_stats(2025)
    service.get_raw_stats(2025)

    assert calls == [2025]


def test_scored_data_cached(service_and_calls):

    service, calls = service_and_calls

    for _ in range(3):

        service.get_scored_stats(
            2025, ScoringFormat.HALF_PPR
        )

    stats = service.get_cache_stats()

    assert stats["scored_data"]["hits"] == 2
    assert stats["scored_data"]["misses"] == 1

    assert calls == [2025]


def test_analytics_cached(service_and_calls):

    service, calls = service_and_calls

    for _ in range(3):

        service.get_analytics(
            2025, ScoringFormat.HALF_PPR
        )

    stats = service.get_cache_stats()

    assert stats["analytics"]["hits"] == 2
    assert stats["analytics"]["misses"] == 1

    assert calls == [2025]


def test_scoring_formats_separate(service_and_calls):

    service, calls = service_and_calls

    standard = service.get_analytics(
        2025, ScoringFormat.STANDARD
    )

    half_ppr = service.get_analytics(
        2025, ScoringFormat.HALF_PPR
    )

    full_ppr = service.get_analytics(
        2025, ScoringFormat.FULL_PPR
    )

    assert standard["points_per_game"][0] == pytest.approx(20)

    assert half_ppr["points_per_game"][0] == pytest.approx(22)

    assert full_ppr["points_per_game"][0] == pytest.approx(24)

    stats = service.get_cache_stats()

    assert stats["analytics"]["size"] == 3
    assert stats["raw_data"]["size"] == 1

    assert calls == [2025]


def test_seasons_cached_separately(service_and_calls):

    service, calls = service_and_calls

    service.get_analytics(
        2024, ScoringFormat.HALF_PPR
    )

    service.get_analytics(
        2025, ScoringFormat.HALF_PPR
    )

    assert calls == [2024, 2025]

    stats = service.get_cache_stats()

    assert stats["analytics"]["size"] == 2


def test_invalidate_season(service_and_calls):

    service, calls = service_and_calls

    for scoring in ScoringFormat:

        service.get_analytics(2025, scoring)

    service.get_analytics(
        2024, ScoringFormat.HALF_PPR
    )

    service.invalidate_season(2025)

    stats = service.get_cache_stats()

    assert stats["raw_data"]["size"] == 1
    assert stats["scored_data"]["size"] == 1
    assert stats["analytics"]["size"] == 1

    service.get_analytics(
        2025, ScoringFormat.HALF_PPR
    )

    assert calls == [2025, 2024, 2025]


def test_clear_all_caches(service_and_calls):

    service, calls = service_and_calls

    service.get_analytics(
        2025, ScoringFormat.HALF_PPR
    )

    service.clear_caches()

    stats = service.get_cache_stats()

    assert stats["raw_data"]["size"] == 0
    assert stats["scored_data"]["size"] == 0
    assert stats["analytics"]["size"] == 0


def test_failed_load_not_cached():

    calls = []

    def failing_loader(season):

        calls.append(season)

        raise ConnectionError("Network failure")

    service = AnalyticsService(
        data_loader=failing_loader
    )

    for _ in range(2):

        with pytest.raises(SeasonDataUnavailableError):

            service.get_analytics(
                2025,
                ScoringFormat.HALF_PPR
            )

    assert len(calls) == 2

    stats = service.get_cache_stats()

    assert stats["raw_data"]["size"] == 0
    assert stats["analytics"]["size"] == 0


def test_cache_shared_between_operations(
    service_and_calls
):

    service, calls = service_and_calls

    service.list_players(
        season=2025,
        scoring_format=ScoringFormat.HALF_PPR
    )

    service.get_player(
        season=2025,
        scoring_format=ScoringFormat.HALF_PPR,
        player_id="001"
    )

    service.get_rankings(
        season=2025,
        scoring_format=ScoringFormat.HALF_PPR,
        position="RB",
        sort_by="points_per_game",
        min_games=1,
        limit=10
    )

    assert calls == [2025]

    stats = service.get_cache_stats()

    assert stats["analytics"]["hits"] == 2
    assert stats["analytics"]["misses"] == 1


def test_cached_dataframe_protected(
    service_and_calls
):

    service, _ = service_and_calls

    stats = service.get_raw_stats(2025)

    # Mutate the returned DataFrame
    stats.drop_in_place("week")

    fresh_stats = service.get_raw_stats(2025)

    assert "week" in fresh_stats.columns
