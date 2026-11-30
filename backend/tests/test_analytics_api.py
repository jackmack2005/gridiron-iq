
import polars as pl
import pytest

from fastapi.testclient import TestClient

from app.main import app

from app.api.dependencies import (
    get_analytics_service
)

from app.services.analytics_service import (
    AnalyticsService
)


@pytest.fixture
def sample_stats():
    """
    Fictional NFL statistics for three players.
    Each player has three recorded performances.
    """

    return pl.DataFrame({
        "player_id": (
            ["001"] * 3
            + ["002"] * 3
            + ["003"] * 3
        ),

        "player_display_name": (
            ["Player A"] * 3
            + ["Player B"] * 3
            + ["Player C"] * 3
        ),

        "position": ["RB"] * 6 + ["WR"] * 3,
        "season": [2025] * 9,
        "season_type": ["REG"] * 9,

        "week": [1, 2, 3] * 3,

        "opponent_team": [
            "CHI", "GB", "MIN"
        ] * 3,

        "passing_yards": [0] * 9,
        "passing_tds": [0] * 9,
        "passing_interceptions": [0] * 9,

        "rushing_yards": [
            100, 200, 300,
            180, 180, 180,
            0, 0, 0
        ],

        "rushing_tds": [0] * 9,

        "receiving_yards": [
            0, 0, 0,
            0, 0, 0,
            100, 150, 200
        ],

        "receiving_tds": [0] * 9,

        "receptions": [
            0, 0, 0,
            0, 0, 0,
            5, 5, 5
        ],

        "rushing_fumbles_lost": [0] * 9,
        "receiving_fumbles_lost": [0] * 9,
        "sack_fumbles_lost": [0] * 9,

        "passing_2pt_conversions": [0] * 9,
        "rushing_2pt_conversions": [0] * 9,
        "receiving_2pt_conversions": [0] * 9,

        "special_teams_tds": [0] * 9
    })


@pytest.fixture
def client(sample_stats):

    def mock_loader(season: int):

        return sample_stats.filter(
            pl.col("season") == season
        )

    service = AnalyticsService(
        data_loader=mock_loader
    )

    app.dependency_overrides[
        get_analytics_service
    ] = lambda: service

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(
            get_analytics_service,
            None
        )


def test_list_players(client):

    response = client.get(
        "/api/v1/players",
        params={"season": 2025}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["count"] == 3
    assert len(data["players"]) == 3


def test_player_search(client):

    response = client.get(
        "/api/v1/players",
        params={
            "season": 2025,
            "search": "player b"
        }
    )

    assert response.status_code == 200

    players = response.json()["players"]

    assert len(players) == 1
    assert players[0]["player_id"] == "002"


def test_player_position_filter(client):

    response = client.get(
        "/api/v1/players",
        params={
            "season": 2025,
            "position": "WR"
        }
    )

    assert response.status_code == 200

    players = response.json()["players"]

    assert len(players) == 1
    assert players[0]["position"] == "WR"


def test_player_pagination(client):

    response = client.get(
        "/api/v1/players",
        params={
            "season": 2025,
            "offset": 1,
            "limit": 1
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert data["count"] == 1
    assert data["players"][0]["player_id"] == "002"


def test_empty_player_search(client):

    response = client.get(
        "/api/v1/players",
        params={
            "season": 2025,
            "search": "Unknown Player"
        }
    )

    assert response.status_code == 200
    assert response.json()["players"] == []


def test_player_details(client):

    response = client.get(
        "/api/v1/players/001",
        params={"season": 2025}
    )

    assert response.status_code == 200

    player = response.json()["player"]

    assert player["player_id"] == "001"
    assert player["games_recorded"] == 3

    assert player["points_per_game"] == pytest.approx(
        20.0
    )


def test_missing_player(client):

    response = client.get(
        "/api/v1/players/999",
        params={"season": 2025}
    )

    assert response.status_code == 404


def test_weekly_performance(client):

    response = client.get(
        "/api/v1/players/001/weekly",
        params={"season": 2025}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["games_recorded"] == 3

    points = [
        game["fantasy_points"]
        for game in data["games"]
    ]

    assert points == [10.0, 20.0, 30.0]


def test_missing_weekly_player(client):

    response = client.get(
        "/api/v1/players/999/weekly",
        params={"season": 2025}
    )

    assert response.status_code == 404


def test_rankings_endpoint(client):

    response = client.get(
        "/api/v1/rankings",
        params={
            "season": 2025,
            "position": "RB",
            "min_games": 1
        }
    )

    assert response.status_code == 200

    players = response.json()["players"]

    assert players[0]["player_id"] == "001"
    assert players[0]["rank"] == 1

    assert players[1]["player_id"] == "002"


def test_consistency_rankings(client):

    response = client.get(
        "/api/v1/rankings",
        params={
            "season": 2025,
            "position": "RB",
            "min_games": 1,
            "sort_by": "consistency_score"
        }
    )

    assert response.status_code == 200

    players = response.json()["players"]

    assert players[0]["player_id"] == "002"
    assert players[0]["consistency_score"] == 100


def test_minimum_games_filter(client):

    response = client.get(
        "/api/v1/rankings",
        params={
            "season": 2025,
            "min_games": 10
        }
    )

    assert response.status_code == 200
    assert response.json()["count"] == 0


@pytest.mark.parametrize(
    "scoring_format, expected",
    [
        ("standard", 15.0),
        ("half_ppr", 17.5),
        ("full_ppr", 20.0)
    ]
)
def test_scoring_formats(
    client,
    scoring_format,
    expected
):

    response = client.get(
        "/api/v1/players/003",
        params={
            "season": 2025,
            "scoring_format": scoring_format
        }
    )

    assert response.status_code == 200

    player = response.json()["player"]

    assert player["points_per_game"] == pytest.approx(
        expected
    )


def test_comparison_endpoint(client):

    response = client.get(
        "/api/v1/compare",
        params=[
            ("season", 2025),
            ("player_ids", "002"),
            ("player_ids", "001")
        ]
    )

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 2

    assert [
        player["player_id"]
        for player in data["players"]
    ] == ["002", "001"]


def test_comparison_missing_player(client):

    response = client.get(
        "/api/v1/compare",
        params=[
            ("season", 2025),
            ("player_ids", "001"),
            ("player_ids", "999")
        ]
    )

    assert response.status_code == 404


def test_comparison_duplicate_players(client):

    response = client.get(
        "/api/v1/compare",
        params=[
            ("season", 2025),
            ("player_ids", "001"),
            ("player_ids", "001")
        ]
    )

    assert response.status_code == 422


def test_comparison_insufficient_players(client):

    response = client.get(
        "/api/v1/compare",
        params={
            "season": 2025,
            "player_ids": "001"
        }
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "endpoint, params",
    [
        (
            "/api/v1/players",
            {"limit": 0}
        ),
        (
            "/api/v1/players",
            {"offset": -1}
        ),
        (
            "/api/v1/players",
            {"position": "K"}
        ),
        (
            "/api/v1/players",
            {"scoring_format": "invalid"}
        ),
        (
            "/api/v1/players",
            {"season": 1900}
        ),
        (
            "/api/v1/rankings",
            {"sort_by": "invalid_metric"}
        ),
        (
            "/api/v1/rankings",
            {"min_games": 0}
        ),
        (
            "/api/v1/rankings",
            {"limit": 1000}
        )
    ]
)
def test_invalid_query_parameters(
    client,
    endpoint,
    params
):

    response = client.get(
        endpoint,
        params=params
    )

    assert response.status_code == 422


def test_unavailable_season(client):

    response = client.get(
        "/api/v1/players",
        params={"season": 2024}
    )

    assert response.status_code == 503


def test_upstream_failure():

    def failing_loader(season: int):
        raise ConnectionError(
            "Simulated network failure"
        )

    service = AnalyticsService(
        data_loader=failing_loader
    )

    app.dependency_overrides[
        get_analytics_service
    ] = lambda: service

    try:
        with TestClient(app) as test_client:

            response = test_client.get(
                "/api/v1/players",
                params={"season": 2025}
            )

            assert response.status_code == 503

    finally:
        app.dependency_overrides.pop(
            get_analytics_service,
            None
        )