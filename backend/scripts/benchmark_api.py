
from statistics import mean, median
from time import perf_counter

from fastapi.testclient import TestClient

from app.main import app

from app.api.dependencies import (
    get_analytics_service
)


REQUEST_COUNT = 30

ENDPOINT = "/api/v1/rankings"

PARAMS = {
    "season": 2025,
    "position": "WR",
    "scoring_format": "half_ppr",
    "sort_by": "consistency_score",
    "min_games": 10,
    "limit": 15
}


def measure_request(client):

    start = perf_counter()

    response = client.get(
        ENDPOINT,
        params=PARAMS
    )

    elapsed = perf_counter() - start

    response.raise_for_status()

    return elapsed * 1000


def print_summary(label, timings):

    print(f"\n--- {label} ---")

    print(f"Requests: {len(timings)}")
    print(f"Average: {mean(timings):.2f} ms")
    print(f"Median: {median(timings):.2f} ms")
    print(f"Fastest: {min(timings):.2f} ms")
    print(f"Slowest: {max(timings):.2f} ms")


def main():

    service = get_analytics_service()

    with TestClient(app) as client:

        print("GridironIQ API Performance Benchmark")

        # Warm up the application
        print("\nWarming up application...")

        measure_request(client)

        # Benchmark uncached requests
        cold_timings = []

        print("\nRunning uncached requests...")

        for _ in range(REQUEST_COUNT):

            service.clear_caches()

            cold_timings.append(
                measure_request(client)
            )

        # Ensure analytics are cached
        measure_request(client)

        # Benchmark cached requests
        warm_timings = []

        print("Running cached requests...")

        for _ in range(REQUEST_COUNT):

            warm_timings.append(
                measure_request(client)
            )

        print_summary(
            "Uncached Requests",
            cold_timings
        )

        print_summary(
            "Cached Requests",
            warm_timings
        )

        cold_average = mean(cold_timings)
        warm_average = mean(warm_timings)

        reduction = (
            (cold_average - warm_average)
            / cold_average
        ) * 100

        print("\n--- Performance Improvement ---")

        print(
            f"Latency reduction: "
            f"{reduction:.2f}%"
        )

        if warm_average > 0:

            speedup = cold_average / warm_average

            print(
                f"Speedup: {speedup:.2f}x"
            )

        print("\n--- Cache Statistics ---")

        for name, stats in (
            service.get_cache_stats().items()
        ):

            print(f"\n{name}:")

            for key, value in stats.items():

                print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
