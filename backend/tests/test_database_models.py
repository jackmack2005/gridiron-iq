
from sqlalchemy import (
    CheckConstraint,
    inspect
)

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from app.db.base import Base

from app.db.models import (
    Player,
    WeeklyPlayerStats,
    SeasonImport
)

from app.analytics.scoring import (
    calculate_fantasy_points
)

import polars as pl


SCORING_COLUMNS = {
    "passing_yards",
    "passing_tds",
    "passing_interceptions",
    "passing_2pt_conversions",
    "rushing_yards",
    "rushing_tds",
    "rushing_fumbles_lost",
    "rushing_2pt_conversions",
    "receiving_yards",
    "receiving_tds",
    "receptions",
    "receiving_fumbles_lost",
    "receiving_2pt_conversions",
    "sack_fumbles_lost",
    "special_teams_tds"
}


def test_registered_tables():

    assert set(Base.metadata.tables) == {
        "players",
        "weekly_player_stats",
        "season_imports"
    }


def test_player_primary_key():

    primary_key = Player.__table__.primary_key

    assert list(primary_key.columns.keys()) == [
        "player_id"
    ]


def test_weekly_composite_primary_key():

    primary_key = (
        WeeklyPlayerStats.__table__.primary_key
    )

    assert list(primary_key.columns.keys()) == [
        "player_id",
        "season",
        "week"
    ]


def test_weekly_player_foreign_key():

    foreign_keys = (
        WeeklyPlayerStats.__table__.foreign_keys
    )

    assert any(
        key.target_fullname == "players.player_id"
        for key in foreign_keys
    )


def test_foreign_key_cascade():

    foreign_key = next(
        iter(
            WeeklyPlayerStats.__table__
            .c.player_id.foreign_keys
        )
    )

    assert foreign_key.ondelete == "CASCADE"


def test_season_import_primary_key():

    primary_key = SeasonImport.__table__.primary_key

    assert list(primary_key.columns.keys()) == [
        "season"
    ]


def test_required_scoring_columns():

    columns = set(
        WeeklyPlayerStats.__table__.columns.keys()
    )

    assert SCORING_COLUMNS.issubset(columns)


def test_scoring_columns_not_nullable():

    table = WeeklyPlayerStats.__table__

    for name in SCORING_COLUMNS:

        assert table.c[name].nullable is False


def test_scoring_columns_have_defaults():

    table = WeeklyPlayerStats.__table__

    for name in SCORING_COLUMNS:

        assert table.c[name].default is not None

        assert (
            table.c[name].server_default
            is not None
        )


def test_weekly_identity_columns():

    columns = set(
        WeeklyPlayerStats.__table__.columns.keys()
    )

    required = {
        "player_id",
        "player_display_name",
        "position",
        "season",
        "season_type",
        "week",
        "opponent_team"
    }

    assert required.issubset(columns)


def test_weekly_indexes():

    indexes = {
        index.name
        for index in WeeklyPlayerStats.__table__.indexes
    }

    assert "ix_weekly_stats_season_week" in indexes

    assert (
        "ix_weekly_stats_season_position"
        in indexes
    )


def test_weekly_check_constraints():

    constraints = {
        constraint.name

        for constraint in (
            WeeklyPlayerStats.__table__.constraints
        )

        if isinstance(
            constraint,
            CheckConstraint
        )
    }

    assert constraints == {
        "ck_weekly_player_stats_valid_season",
        "ck_weekly_player_stats_valid_week",
        "ck_weekly_player_stats_regular_season_only"
    }


def test_season_import_constraints():

    constraints = {
        constraint.name

        for constraint in (
            SeasonImport.__table__.constraints
        )

        if isinstance(
            constraint,
            CheckConstraint
        )
    }

    assert constraints == {
        "ck_season_imports_valid_season",
        "ck_season_imports_valid_record_count",
        "ck_season_imports_valid_player_count"
    }


def test_player_relationship():

    relationships = inspect(Player).relationships

    assert "weekly_stats" in relationships

    assert relationships["weekly_stats"].uselist


def test_weekly_relationship():

    relationships = (
        inspect(WeeklyPlayerStats).relationships
    )

    assert "player" in relationships

    assert not relationships["player"].uselist


def test_bidirectional_relationship():

    player = Player(
        player_id="001",
        player_name="Test Player",
        position="RB"
    )

    game = WeeklyPlayerStats(
        season=2025,
        week=1,
        player_display_name="Test Player",
        position="RB"
    )

    player.weekly_stats.append(game)

    assert game.player is player
    assert game in player.weekly_stats


def test_player_postgresql_ddl():

    ddl = str(
        CreateTable(
            Player.__table__
        ).compile(
            dialect=postgresql.dialect()
        )
    )

    assert "CREATE TABLE players" in ddl
    assert "PRIMARY KEY" in ddl


def test_weekly_postgresql_ddl():

    ddl = str(
        CreateTable(
            WeeklyPlayerStats.__table__
        ).compile(
            dialect=postgresql.dialect()
        )
    )

    assert "CREATE TABLE weekly_player_stats" in ddl
    assert "PRIMARY KEY" in ddl
    assert "FOREIGN KEY" in ddl
    assert "ON DELETE CASCADE" in ddl


def test_season_import_postgresql_ddl():

    ddl = str(
        CreateTable(
            SeasonImport.__table__
        ).compile(
            dialect=postgresql.dialect()
        )
    )

    assert "CREATE TABLE season_imports" in ddl


def test_database_scoring_compatibility():

    record = {
        column: 0
        for column in SCORING_COLUMNS
    }

    record.update({
        "rushing_yards": 85,
        "rushing_tds": 1,
        "receiving_yards": 40,
        "receptions": 5
    })

    stats = pl.DataFrame([record])

    result = calculate_fantasy_points(stats)

    assert (
        result["calculated_fantasy_points"][0]
        == 21.0
    )
