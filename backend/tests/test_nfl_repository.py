
from unittest.mock import MagicMock

import polars as pl
import pytest

from app.db.repositories.nfl_repository import (
    NFLRepository,
    SeasonNotImportedError,
    SCORING_COLUMNS,
    WEEKLY_SCHEMA,
    chunk_records
)


@pytest.fixture
def sample_record():

    return {
        "player_id": "001",
        "player_display_name": "Player A",
        "position": "RB",
        "season": 2025,
        "week": 1,
        "season_type": "REG",
        "opponent_team": "CHI",

        **{
            column: 0
            for column in SCORING_COLUMNS
        }
    }


def test_chunk_records():

    records = [
        {"id": number}
        for number in range(2500)
    ]

    batches = list(
        chunk_records(records)
    )

    assert [
        len(batch)
        for batch in batches
    ] == [1000, 1000, 500]


def test_empty_chunks():

    assert list(
        chunk_records([])
    ) == []


def test_invalid_batch_size():

    with pytest.raises(ValueError):

        list(
            chunk_records(
                [{"id": 1}],
                batch_size=0
            )
        )


def test_get_weekly_stats(sample_record):

    session = MagicMock()

    session.execute.return_value \
        .mappings.return_value = [
            sample_record
        ]

    repository = NFLRepository(session)

    result = repository.get_weekly_stats(
        2025
    )

    assert isinstance(
        result,
        pl.DataFrame
    )

    assert result.height == 1
    assert result.schema == WEEKLY_SCHEMA

    assert result["player_id"][0] == "001"


def test_missing_season():

    session = MagicMock()

    session.execute.return_value \
        .mappings.return_value = []

    repository = NFLRepository(session)

    with pytest.raises(
        SeasonNotImportedError
    ):

        repository.get_weekly_stats(2025)


def test_empty_season_replacement():

    session = MagicMock()

    repository = NFLRepository(session)

    with pytest.raises(
        ValueError,
        match="empty data"
    ):

        repository.replace_weekly_stats(
            2025,
            []
        )

    session.execute.assert_not_called()


def test_mismatched_season_replacement(
    sample_record
):

    session = MagicMock()

    repository = NFLRepository(session)

    with pytest.raises(
        ValueError,
        match="requested season"
    ):

        repository.replace_weekly_stats(
            2024,
            [sample_record]
        )

    session.execute.assert_not_called()


def test_replace_weekly_stats(
    sample_record
):

    session = MagicMock()

    repository = NFLRepository(session)

    repository.replace_weekly_stats(
        2025,
        [sample_record]
    )

    # One DELETE and one INSERT.
    assert session.execute.call_count == 2

    # Transaction management belongs to
    # the ingestion service.
    session.commit.assert_not_called()


def test_upsert_players():

    session = MagicMock()

    repository = NFLRepository(session)

    repository.upsert_players([
        {
            "player_id": "001",
            "player_name": "Player A",
            "position": "RB"
        }
    ])

    session.execute.assert_called_once()
    session.commit.assert_not_called()


def test_save_import_metadata():

    session = MagicMock()

    repository = NFLRepository(session)

    repository.save_import_metadata(
        season=2025,
        record_count=6041,
        player_count=611
    )

    session.execute.assert_called_once()
    session.commit.assert_not_called()


def test_refresh_player_metadata():

    session = MagicMock()

    repository = NFLRepository(session)

    repository.refresh_player_metadata()

    session.execute.assert_called_once()
    session.commit.assert_not_called()
