
from sqlalchemy import select

from app.db.session import get_session_factory

from app.db.models import (
    Player,
    WeeklyPlayerStats,
    SeasonImport
)


def main():

    session_factory = get_session_factory()

    with session_factory() as session:

        try:

            player = Player(
                player_id="test-player-001",
                player_name="Database Test Player",
                position="RB"
            )

            weekly_stats = WeeklyPlayerStats(
                season=2025,
                week=1,
                player_display_name="Database Test Player",
                position="RB",
                opponent_team="CHI",
                rushing_yards=85,
                rushing_tds=1,
                receiving_yards=40,
                receptions=5
            )

            # Establish the relationship
            player.weekly_stats.append(
                weekly_stats
            )

            session.add(player)

            session.add(
                SeasonImport(
                    season=2025,
                    record_count=1,
                    player_count=1,
                    data_source="test"
                )
            )

            # Send SQL statements to PostgreSQL
            # without committing the transaction.
            session.flush()

            result = session.execute(
                select(Player).where(
                    Player.player_id == "test-player-001"
                )
            ).scalar_one()

            print("--- Player Record ---")

            print(f"Player ID: {result.player_id}")
            print(f"Name: {result.player_name}")
            print(f"Position: {result.position}")

            print("\n--- Related Weekly Statistics ---")

            for game in result.weekly_stats:

                print(f"Season: {game.season}")
                print(f"Week: {game.week}")

                print(
                    f"Rushing yards: "
                    f"{game.rushing_yards}"
                )

                print(
                    f"Receiving yards: "
                    f"{game.receiving_yards}"
                )

                print(f"Receptions: {game.receptions}")

            assert len(result.weekly_stats) == 1

            assert (
                result.weekly_stats[0].rushing_yards
                == 85
            )

            print(
                "\nDatabase model verification successful!"
            )

        finally:

            # Remove all temporary changes.
            session.rollback()

            print(
                "Transaction rolled back. "
                "No test records were permanently saved."
            )


if __name__ == "__main__":
    main()
