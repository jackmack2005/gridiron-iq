
from collections import OrderedDict
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from threading import RLock
from time import monotonic
from typing import Generic, TypeVar


K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


@dataclass
class CacheEntry(Generic[V]):
    value: V
    expires_at: float


@dataclass(frozen=True)
class CacheStats:
    hits: int
    misses: int
    evictions: int
    size: int
    max_size: int

    @property
    def hit_rate(self) -> float:

        total = self.hits + self.misses

        if total == 0:
            return 0.0

        return (self.hits / total) * 100


class TTLCache(Generic[K, V]):
    """
    Thread-safe, size-limited cache with expiration
    and least recently used eviction.
    """

    def __init__(
        self,
        max_size: int = 10,
        clock: Callable[[], float] = monotonic
    ):

        if max_size < 1:
            raise ValueError(
                "Maximum cache size must be at least 1."
            )

        self.max_size = max_size
        self._clock = clock

        self._entries: OrderedDict[
            K, CacheEntry[V]
        ] = OrderedDict()

        self._lock = RLock()

        self._hits = 0
        self._misses = 0
        self._evictions = 0

    def _remove_expired(self):

        now = self._clock()

        expired_keys = [
            key
            for key, entry in self._entries.items()
            if entry.expires_at <= now
        ]

        for key in expired_keys:
            del self._entries[key]

    def get_or_create(
        self,
        key: K,
        factory: Callable[[], V],
        ttl_seconds: float
    ) -> V:
        """
        Return a cached value or generate and store
        a new value when the cache misses.
        """

        if ttl_seconds <= 0:
            raise ValueError(
                "Cache lifetime must be positive."
            )

        with self._lock:

            self._remove_expired()

            if key in self._entries:

                self._hits += 1

                # Mark this key as recently accessed
                self._entries.move_to_end(key)

                return self._entries[key].value

            self._misses += 1

            # Generate the value only on a cache miss
            value = factory()

            # Remove the least recently used entry
            # if the cache has reached its limit
            if len(self._entries) >= self.max_size:

                self._entries.popitem(last=False)

                self._evictions += 1

            self._entries[key] = CacheEntry(
                value=value,
                expires_at=self._clock() + ttl_seconds
            )

            return value

    def invalidate(self, key: K) -> bool:
        """Remove a specific cached value."""

        with self._lock:

            return self._entries.pop(key, None) is not None

    def clear(self):
        """Remove all cached values."""

        with self._lock:

            self._entries.clear()

    def stats(self) -> CacheStats:
        """Return cache performance statistics."""

        with self._lock:

            self._remove_expired()

            return CacheStats(
                hits=self._hits,
                misses=self._misses,
                evictions=self._evictions,
                size=len(self._entries),
                max_size=self.max_size
            )