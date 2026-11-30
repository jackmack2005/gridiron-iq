
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.core.cache import TTLCache


def test_cache_miss():

    cache = TTLCache()

    result = cache.get_or_create(
        "test",
        lambda: 100,
        ttl_seconds=60
    )

    assert result == 100
    assert cache.stats().misses == 1
    assert cache.stats().size == 1


def test_cache_hit():

    cache = TTLCache()

    cache.get_or_create(
        "test", lambda: 100, 60
    )

    result = cache.get_or_create(
        "test", lambda: 200, 60
    )

    assert result == 100
    assert cache.stats().hits == 1
    assert cache.stats().misses == 1


def test_factory_executes_once():

    cache = TTLCache()

    calls = []

    def factory():

        calls.append(1)

        return 100

    for _ in range(5):

        cache.get_or_create(
            "test", factory, 60
        )

    assert len(calls) == 1


def test_cache_expiration():

    current_time = [0.0]

    cache = TTLCache(
        clock=lambda: current_time[0]
    )

    cache.get_or_create(
        "test", lambda: 100, 60
    )

    current_time[0] = 59

    assert cache.get_or_create(
        "test", lambda: 200, 60
    ) == 100

    current_time[0] = 60

    assert cache.get_or_create(
        "test", lambda: 200, 60
    ) == 200

    assert cache.stats().misses == 2


def test_maximum_cache_size():

    cache = TTLCache(max_size=2)

    for key in ["a", "b", "c"]:

        cache.get_or_create(
            key, lambda: 100, 60
        )

    assert cache.stats().size == 2
    assert cache.stats().evictions == 1


def test_lru_eviction():

    cache = TTLCache(max_size=2)

    cache.get_or_create("a", lambda: 1, 60)
    cache.get_or_create("b", lambda: 2, 60)

    # Make a the most recently used entry
    cache.get_or_create("a", lambda: 10, 60)

    # This should evict b
    cache.get_or_create("c", lambda: 3, 60)

    assert cache.get_or_create(
        "a", lambda: 10, 60
    ) == 1

    assert cache.get_or_create(
        "b", lambda: 20, 60
    ) == 20


def test_cache_invalidation():

    cache = TTLCache()

    cache.get_or_create(
        "test", lambda: 100, 60
    )

    assert cache.invalidate("test") is True

    assert cache.get_or_create(
        "test", lambda: 200, 60
    ) == 200


def test_invalidate_missing_key():

    cache = TTLCache()

    assert cache.invalidate("missing") is False


def test_clear_cache():

    cache = TTLCache()

    cache.get_or_create("a", lambda: 1, 60)
    cache.get_or_create("b", lambda: 2, 60)

    cache.clear()

    assert cache.stats().size == 0


def test_cache_hit_rate():

    cache = TTLCache()

    for _ in range(4):

        cache.get_or_create(
            "test", lambda: 100, 60
        )

    assert cache.stats().hit_rate == pytest.approx(
        75.0
    )


def test_empty_cache_hit_rate():

    cache = TTLCache()

    assert cache.stats().hit_rate == 0


def test_factory_failure_not_cached():

    cache = TTLCache()

    def failing_factory():

        raise ConnectionError("Data unavailable")

    with pytest.raises(ConnectionError):

        cache.get_or_create(
            "test", failing_factory, 60
        )

    assert cache.stats().size == 0

    assert cache.get_or_create(
        "test", lambda: 100, 60
    ) == 100


def test_invalid_max_size():

    with pytest.raises(ValueError):

        TTLCache(max_size=0)


def test_invalid_ttl():

    cache = TTLCache()

    with pytest.raises(ValueError):

        cache.get_or_create(
            "test", lambda: 100, 0
        )


def test_expired_entries_removed():

    current_time = [0.0]

    cache = TTLCache(
        clock=lambda: current_time[0]
    )

    cache.get_or_create(
        "test", lambda: 100, 60
    )

    current_time[0] = 61

    assert cache.stats().size == 0


def test_concurrent_access():

    cache = TTLCache()

    calls = []

    def factory():

        calls.append(1)

        return 100

    def request():

        return cache.get_or_create(
            "test", factory, 60
        )

    with ThreadPoolExecutor(max_workers=8) as pool:

        results = list(
            pool.map(
                lambda _: request(),
                range(20)
            )
        )

    assert results == [100] * 20
    assert len(calls) == 1
    assert cache.stats().misses == 1
    assert cache.stats().hits == 19