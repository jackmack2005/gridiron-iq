
import polars as pl

from sqlalchemy import delete, select, text, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import (
    Player,
    WeeklyPlayerStats,
    SeasonImport
)

from app.db.session import get_session_factory


class SeasonNotImportedError(Exception):
    """Raised when a season has not been imported."""


WEEKLY_IDENTITY_COLUMNS = [
    "player_id",
    "player_display_name",
    "position",
    "season",
    "week",
    "season_type",
    "opponent_team"
]


SCORING_COLUMNS = [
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
]


WEEKLY_COLUMNS = (
    WEEKLY_IDENTITY_COLUMNS + SCORING_COLUMNS
)


WEEKLY_SCHEMA = {
    "player_id": pl.String,
    "player_display_name": pl.String,
    "position": pl.String,
    "season": pl.Int32,
    "week": pl.Int32,
    "season_type": pl.String,
    "opponent_team": pl.String,
    **{
        column: pl.Int32
        for column in SCORING_COLUMNS
    }
}


def chunk_records(
    records: list[dict],
    batch_size: int = 1000
):
    """Yield smaller batches of database records."""

    if batch_size < 1:
        raise ValueError(
            "Batch size must be positive."
        )

    for start in range(
        0,
        len(records),
        batch_size
    ):

        yield records[
            start:start + batch_size
        ]


class NFLRepository:

    def __init__(self, session: Session):

        self.session = session

    def upsert_players(
        self,
        players: list[dict]
    ):
        """Insert new player identities."""

        for batch in chunk_records(players):

            statement = insert(Player).values(batch)

            statement = (
                statement.on_conflict_do_nothing(
                    index_elements=[
                        Player.player_id
                    ]
                )
            )

            self.session.execute(statement)

    def replace_weekly_stats(
        self,
        season: int,
        records: list[dict]
    ):
        """Replace weekly records for one season."""

        if not records:
            raise ValueError(
                "Cannot replace a season with empty data."
            )

        if any(
            record["season"] != season
            for record in records
        ):
            raise ValueError(
                "Records must belong to the requested season."
            )

        delete_statement = delete(
            WeeklyPlayerStats
        ).where(
            WeeklyPlayerStats.season == season
        )

        self.session.execute(delete_statement)

        for batch in chunk_records(records):

            statement = insert(
                WeeklyPlayerStats
            ).values(batch)

            self.session.execute(statement)

    def refresh_player_metadata(self):
        """
        Update player identity information using
        the latest stored weekly performance.
        """

        statement = text("""
            UPDATE players AS p
            SET
                player_name = latest.player_display_name,
                position = latest.position,
                updated_at = CURRENT_TIMESTAMP
            FROM (
                SELECT DISTINCT ON (player_id)
                    player_id,
                    player_display_name,
                    position
                FROM weekly_player_stats
                ORDER BY
                    player_id,
                    season DESC,
                    week DESC
            ) AS latest
            WHERE p.player_id = latest.player_id
              AND (
                  p.player_name IS DISTINCT FROM
                      latest.player_display_name
                  OR
                  p.position IS DISTINCT FROM
                      latest.position
              )
        """)

        self.session.execute(statement)

    def save_import_metadata(
        self,
        season: int,
        record_count: int,
        player_count: int
    ):
        """Insert or update successful import metadata."""

        statement = insert(
            SeasonImport
        ).values(
            season=season,
            record_count=record_count,
            player_count=player_count,
            data_source="nflverse"
        )

        statement = (
            statement.on_conflict_do_update(
                index_elements=[
                    SeasonImport.season
                ],
                set_={
                    "record_count":
                        statement.excluded.record_count,

                    "player_count":
                        statement.excluded.player_count,

                    "data_source":
                        statement.excluded.data_source,

                    "imported_at": func.now()
                }
            )
        )

        self.session.execute(statement)

    def get_season_import(
        self,
        season: int
    ) -> SeasonImport | None:

        return self.session.get(
            SeasonImport,
            season
        )

    def get_weekly_stats(
        self,
        season: int
    ) -> pl.DataFrame:
        """Retrieve weekly statistics as a Polars DataFrame."""

        table = WeeklyPlayerStats.__table__

        columns = [
            table.c[column]
            for column in WEEKLY_COLUMNS
        ]

        statement = (
            select(*columns)
            .where(table.c.season == season)
            .order_by(
                table.c.player_id,
                table.c.week
            )
        )

        records = [
            dict(row)
            for row in self.session.execute(
                statement
            ).mappings()
        ]

        if not records:

            raise SeasonNotImportedError(
                f"No stored NFL statistics for season "
                f"{season}. Import the season first."
            )

        return pl.DataFrame(
            records,
            schema=WEEKLY_SCHEMA
        )


def load_stored_player_stats(
    season: int
) -> pl.DataFrame:
    """Load NFL statistics directly from PostgreSQL."""

    session_factory = get_session_factory()

    with session_factory() as session:

        repository = NFLRepository(session)

        return repository.get_weekly_stats(season)
