
from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter

import polars as pl

from sqlalchemy import text

from app.analytics.player_rankings import (
    SUPPORTED_POSITIONS
)

from app.db.repositories.nfl_repository import (
    NFLRepository,
    WEEKLY_COLUMNS,
    SCORING_COLUMNS,
    WEEKLY_SCHEMA
)

from app.db.session import get_session_factory

from app.services.nfl_data import (
    load_player_stats
)


@dataclass(frozen=True)
class PreparedSeasonData:

    season: int
    source_record_count: int
    players: list[dict]
    weekly_records: list[dict]


@dataclass(frozen=True)
class ImportResult:

    season: int
    source_record_count: int
    imported_record_count: int
    player_count: int
    elapsed_seconds: float


def prepare_season_data(
    stats: pl.DataFrame,
    season: int
) -> PreparedSeasonData:
    """
    Validate and transform NFLverse statistics
    into database-compatible records.
    """

    if season < 1999:

        raise ValueError(
            "Season must be 1999 or later."
        )

    missing_columns = [
        column
        for column in WEEKLY_COLUMNS
        if column not in stats.columns
    ]

    if missing_columns:

        raise ValueError(
            f"Missing required columns: "
            f"{missing_columns}"
        )

    source_record_count = stats.height

    stats = stats.filter(
        (pl.col("season_type") == "REG")
        & pl.col("position").is_in(
            SUPPORTED_POSITIONS
        )
    )

    if stats.is_empty():

        raise ValueError(
            "No supported regular-season "
            "player statistics available."
        )

    required_identity = [
        "player_id",
        "player_display_name",
        "position",
        "season",
        "week",
        "season_type"
    ]

    for column in required_identity:

        if stats[column].null_count() > 0:

            raise ValueError(
                f"Missing identity values in "
                f"column: {column}"
            )

    for column in [
        "player_id",
        "player_display_name"
    ]:

        if stats.filter(
            pl.col(column).str.strip_chars() == ""
        ).height > 0:

            raise ValueError(
                f"Empty identity values in "
                f"column: {column}"
            )

    if stats.filter(
        pl.col("season") != season
    ).height > 0:

        raise ValueError(
            "Dataset contains unexpected seasons."
        )

    if stats.filter(
        ~pl.col("week").is_between(1, 18)
    ).height > 0:

        raise ValueError(
            "Dataset contains invalid week numbers."
        )

    duplicates = (
        stats
        .group_by([
            "player_id",
            "season",
            "week"
        ])
        .len()
        .filter(pl.col("len") > 1)
    )

    if not duplicates.is_empty():

        raise ValueError(
            f"Dataset contains "
            f"{duplicates.height} "
            f"duplicate weekly keys."
        )

    # Reject unexpected non-integer scoring types.
    # Casting decimal values directly to integers
    # could silently truncate information.

    for column in SCORING_COLUMNS:

        dtype = stats.schema[column]

        if (
            not dtype.is_integer()
            and dtype != pl.Null
        ):

            raise ValueError(
                f"Expected integer statistics "
                f"for column: {column}"
            )

    # Match the scoring engine's treatment
    # of missing statistics.

    stats = stats.with_columns([
        pl.col(column)
        .fill_null(0)
        .cast(pl.Int32)

        for column in SCORING_COLUMNS
    ])

    stats = stats.select(
        WEEKLY_COLUMNS
    ).cast(WEEKLY_SCHEMA)

    stats = stats.sort([
        "player_id",
        "season",
        "week"
    ])

    # One identity record per player,
    # using their latest performance.

    players = (
        stats
        .unique(
            subset=["player_id"],
            keep="last",
            maintain_order=True
        )
        .select([
            "player_id",

            pl.col("player_display_name")
            .alias("player_name"),

            "position"
        ])
        .to_dicts()
    )

    weekly_records = stats.to_dicts()

    return PreparedSeasonData(
        season=season,
        source_record_count=source_record_count,
        players=players,
        weekly_records=weekly_records
    )


class NFLIngestionService:

    def __init__(
        self,
        data_loader: Callable[
            [int], pl.DataFrame
        ] = load_player_stats
    ):

        self.data_loader = data_loader

    def import_season(
        self,
        season: int
    ) -> ImportResult:
        """Import a complete NFL season snapshot."""

        start_time = perf_counter()

        if season < 1999:

            raise ValueError(
                "Season must be 1999 or later."
            )

        # Extract and transform before opening
        # the database transaction.

        stats = self.data_loader(season)

        prepared = prepare_season_data(
            stats,
            season
        )

        session_factory = get_session_factory()

        # Automatically commit on success
        # or roll back if an exception occurs.

        with session_factory.begin() as session:

            # Serialize import transactions to avoid
            # concurrent season replacements.
            session.execute(
                text(
                    "SELECT pg_advisory_xact_lock(140037)"
                )
            )

            repository = NFLRepository(session)

            repository.upsert_players(
                prepared.players
            )

            repository.replace_weekly_stats(
                season,
                prepared.weekly_records
            )

            repository.refresh_player_metadata()

            repository.save_import_metadata(
                season=season,

                record_count=len(
                    prepared.weekly_records
                ),

                player_count=len(
                    prepared.players
                )
            )

        elapsed = perf_counter() - start_time

        return ImportResult(
            season=season,

            source_record_count=(
                prepared.source_record_count
            ),

            imported_record_count=len(
                prepared.weekly_records
            ),

            player_count=len(
                prepared.players
            ),

            elapsed_seconds=elapsed
        )
