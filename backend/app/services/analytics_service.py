from threading import RLock

from datetime import date

from app.core.cache import TTLCache

from collections.abc import Callable

import polars as pl

from app.services.nfl_data import load_player_stats

from app.analytics.scoring import (
    calculate_fantasy_points,
    STANDARD,
    HALF_PPR,
    FULL_PPR
)

from app.analytics.player_rankings import (
    build_player_analytics,
    rank_players,
    compare_players
)

from app.schemas.analytics import ScoringFormat


SCORING_SETTINGS = {
    ScoringFormat.STANDARD: STANDARD,
    ScoringFormat.HALF_PPR: HALF_PPR,
    ScoringFormat.FULL_PPR: FULL_PPR
}

HISTORICAL_CACHE_TTL = 24 * 60 * 60
CURRENT_SEASON_CACHE_TTL = 15 * 60

RAW_CACHE_SIZE = 4
SCORED_CACHE_SIZE = 8
ANALYTICS_CACHE_SIZE = 12


def get_cache_ttl(season: int) -> int:
    """
    Determine how long a season's data should be cached.
    """

    today = date.today()

    current_season = (
        today.year
        if today.month >= 9
        else today.year - 1
    )

    if season >= current_season:
        return CURRENT_SEASON_CACHE_TTL

    return HISTORICAL_CACHE_TTL

class PlayerNotFoundError(Exception):
    """Raised when a requested player does not exist."""


class SeasonDataUnavailableError(Exception):
    """Raised when NFL season data cannot be retrieved."""


class AnalyticsService:

    def __init__(
        self,
        data_loader: Callable[[int], pl.DataFrame] = load_player_stats
    ):
        self.data_loader = data_loader
        
        self._raw_cache = TTLCache[
            int, pl.DataFrame
        ](max_size=RAW_CACHE_SIZE)

        self._scored_cache = TTLCache[
            tuple[int, ScoringFormat], pl.DataFrame
        ](max_size=SCORED_CACHE_SIZE)

        self._analytics_cache = TTLCache[
            tuple[int, ScoringFormat], pl.DataFrame
        ](max_size=ANALYTICS_CACHE_SIZE)

        self._cache_lock = RLock()
        
    def get_raw_stats(
        self,
        season: int
    ) -> pl.DataFrame:
        """Retrieve chaced or fresh NFL statistics."""
        
        def load_data():
            
            try:
                stats = self.data_loader(season)
                
            except Exception as exc:
                raise SeasonDataUnavailableError(
                    f"NFL data is unavailable for season {season}."
                ) from exc
                
            if stats.is_empty():
                raise SeasonDataUnavailableError(
                    f"No NFL statistics available for season {season}."
                )
                
            return stats
        
        with self._cache_lock:
            
            return self._raw_cache.get_or_create(
                key=season,
                factory=load_data,
                ttl_seconds=get_cache_ttl(season)
            ).clone()

    def get_scored_stats(
        self,
        season: int,
        scoring_format: ScoringFormat
    ) -> pl.DataFrame:
        """Retrieve cached or newly calculated fantasy scores."""

        key = (season, scoring_format)
        
        def score_data():
            
            stats = self.get_raw_stats(season)
            
            settings = SCORING_SETTINGS[scoring_format]
            
            return calculate_fantasy_points(
                stats,
                settings
            )
        
        with self._cache_lock:
            
            return self._scored_cache.get_or_create(
                key=key,
                factory=score_data,
                ttl_seconds=get_cache_ttl(season)
            ).clone()

    def get_analytics(
        self,
        season: int,
        scoring_format: ScoringFormat
    ) -> pl.DataFrame:
        """Retrieve cached or newly generated player analytics."""

        key = (season, scoring_format)
        
        def generate_analytics():
            
            stats = self.get_scored_stats(
                season,
                scoring_format
            )

            return build_player_analytics(stats)
        
        with self._cache_lock:
            
            return self._analytics_cache.get_or_create(
                key=key,
                factory=generate_analytics,
                ttl_seconds=get_cache_ttl(season)
            ).clone()

    def list_players(
        self,
        season: int,
        scoring_format: ScoringFormat,
        search: str | None = None,
        position: str | None = None,
        offset: int = 0,
        limit: int = 50
    ) -> tuple[int, list[dict]]:
        """Search, filter and paginate available players."""

        analytics = self.get_analytics(
            season,
            scoring_format
        )

        if search:
            analytics = analytics.filter(
                pl.col("player_name")
                .str.to_lowercase()
                .str.contains(
                    search.strip().lower(),
                    literal=True
                )
            )

        if position:
            analytics = analytics.filter(
                pl.col("position") == position
            )

        analytics = analytics.sort(
            ["player_name", "player_id"]
        )

        total = analytics.height

        players = (
            analytics
            .slice(offset, limit)
            .select([
                "player_id",
                "player_name",
                "position",
                "season"
            ])
            .to_dicts()
        )

        return total, players

    def get_player(
        self,
        season: int,
        scoring_format: ScoringFormat,
        player_id: str
    ) -> dict:
        """Retrieve analytics for an individual player."""

        analytics = self.get_analytics(
            season,
            scoring_format
        )

        player = analytics.filter(
            pl.col("player_id") == player_id
        )

        if player.is_empty():
            raise PlayerNotFoundError(
                f"Player not found: {player_id}"
            )

        return player.to_dicts()[0]

    def get_weekly_performance(
        self,
        season: int,
        scoring_format: ScoringFormat,
        player_id: str
    ) -> tuple[str, list[dict]]:
        """Retrieve weekly fantasy performance."""

        stats = self.get_scored_stats(
            season,
            scoring_format
        )

        player = stats.filter(
            (pl.col("player_id") == player_id)
            & pl.col("position").is_in(
                ["QB", "RB", "WR", "TE"]
            )
            & pl.col(
                "calculated_fantasy_points"
            ).is_not_null()
        ).sort("week")

        if player.is_empty():
            raise PlayerNotFoundError(
                f"Player not found: {player_id}"
            )

        player_name = player["player_display_name"][-1]

        games = player.select([
            "week",
            "opponent_team",
            pl.col("calculated_fantasy_points")
            .alias("fantasy_points")
        ]).to_dicts()

        return player_name, games

    def get_rankings(
        self,
        season: int,
        scoring_format: ScoringFormat,
        position: str | None,
        sort_by: str,
        min_games: int,
        limit: int,
        descending: bool | None = None
    ) -> list[dict]:
        """Generate configurable player rankings."""

        analytics = self.get_analytics(
            season,
            scoring_format
        )

        rankings = rank_players(
            analytics,
            position=position,
            sort_by=sort_by,
            min_games=min_games,
            limit=limit,
            descending=descending
        )

        return rankings.to_dicts()

    def get_comparison(
        self,
        season: int,
        scoring_format: ScoringFormat,
        player_ids: list[str]
    ) -> list[dict]:
        """Compare multiple players by unique ID."""

        player_ids = list(dict.fromkeys(player_ids))

        if len(player_ids) < 2:
            raise ValueError(
                "At least two unique players are required."
            )

        analytics = self.get_analytics(
            season,
            scoring_format
        )

        available_ids = set(
            analytics["player_id"].to_list()
        )

        missing_ids = [
            player_id for player_id in player_ids
            if player_id not in available_ids
        ]

        if missing_ids:
            raise PlayerNotFoundError(
                f"Players not found: {missing_ids}"
            )

        comparison = compare_players(
            analytics,
            player_ids
        )

        return comparison.to_dicts()
    
    
    def invalidate_season(self, season: int):
        """Remove cached data for a specific NFL season."""

        with self._cache_lock:

            self._raw_cache.invalidate(season)

            for scoring_format in ScoringFormat:

                key = (season, scoring_format)

                self._scored_cache.invalidate(key)
                self._analytics_cache.invalidate(key)


    def clear_caches(self):
        """Clear all cached NFL statistics and analytics."""

        with self._cache_lock:

            self._raw_cache.clear()
            self._scored_cache.clear()
            self._analytics_cache.clear()


    def get_cache_stats(self) -> dict:
        """Retrieve performance statistics for all caches."""

        from dataclasses import asdict

        with self._cache_lock:

            caches = {
                "raw_data": self._raw_cache,
                "scored_data": self._scored_cache,
                "analytics": self._analytics_cache
            }

            results = {}

            for name, cache in caches.items():

                stats = cache.stats()

                results[name] = {
                    **asdict(stats),
                    "hit_rate": stats.hit_rate
                }

            return results
