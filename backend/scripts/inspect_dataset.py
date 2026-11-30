
import polars as pl

from app.services.nfl_data import load_player_stats
from app.analytics.player_rankings import SUPPORTED_POSITIONS


def main():

    stats = load_player_stats(2025)

    print("--- Dataset Schema ---")

    for column, dtype in stats.schema.items():
        print(f"{column}: {dtype}")

    print(f"\nTotal records: {stats.height:,}")

    supported = stats.filter(
        pl.col("position").is_in(SUPPORTED_POSITIONS)
    )

    print(
        f"Supported offensive records: "
        f"{supported.height:,}"
    )

    print(
        f"Unique player IDs: "
        f"{supported['player_id'].drop_nulls().n_unique():,}"
    )

    print("\n--- Position Distribution ---")

    print(
        stats.group_by("position")
        .len()
        .sort("len", descending=True)
    )

    print("\n--- Missing Identity Fields ---")

    for column in [
        "player_id",
        "player_display_name",
        "position",
        "season",
        "week"
    ]:

        print(
            f"{column}: "
            f"{supported[column].null_count()}"
        )

    duplicates = (
        supported
        .group_by(["player_id", "season", "week"])
        .len()
        .filter(pl.col("len") > 1)
    )

    print("\n--- Duplicate Weekly Records ---")

    print(f"Duplicate keys: {duplicates.height}")

    if not duplicates.is_empty():
        print(duplicates.head(20))


if __name__ == "__main__":
    main()
