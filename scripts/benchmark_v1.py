
import gc
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

OUTPUT_PATH = (
    PROJECT_ROOT / "docs" / "v2" / "baseline-results.json"
)

PROCESS = psutil.Process()


def memory_mb():
    """Return current process RSS memory in MiB."""
    return PROCESS.memory_info().rss / 1024**2


def percentile(values, percent):
    """Calculate a linearly interpolated percentile."""
    ordered = sorted(values)

    index = (len(ordered) - 1) * percent / 100
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)

    fraction = index - lower

    return (
        ordered[lower]
        + (ordered[upper] - ordered[lower]) * fraction
    )


def benchmark(name, function, runs=30, warmups=3):
    """Benchmark first-call and warmed execution latency."""

    print(f"\nBenchmarking: {name}")

    gc.collect()

    memory_before = memory_mb()

    start = time.perf_counter()
    function()
    first_call_ms = (time.perf_counter() - start) * 1000

    for _ in range(warmups):
        function()

    timings = []

    for _ in range(runs):
        start = time.perf_counter()
        function()
        elapsed = (time.perf_counter() - start) * 1000
        timings.append(elapsed)

    memory_after = memory_mb()

    result = {
        "name": name,
        "runs": runs,
        "warmups": warmups,
        "first_call_ms": round(first_call_ms, 3),
        "mean_ms": round(statistics.mean(timings), 3),
        "median_ms": round(statistics.median(timings), 3),
        "min_ms": round(min(timings), 3),
        "max_ms": round(max(timings), 3),
        "p95_ms": round(percentile(timings, 95), 3),
        "memory_before_mb": round(memory_before, 3),
        "memory_after_mb": round(memory_after, 3),
        "memory_change_mb": round(
            memory_after - memory_before, 3
        ),
    }

    print(json.dumps(result, indent=2))

    return result


def main():
    print("=" * 60)
    print("TripSense AI v1.0 — Service Benchmark")
    print("=" * 60)

    initial_memory = memory_mb()

    import_start = time.perf_counter()

    from services.trip_planner import TripPlanner

    import_ms = (
        time.perf_counter() - import_start
    ) * 1000

    start = time.perf_counter()

    planner = TripPlanner()

    initialization_ms = (
        time.perf_counter() - start
    ) * 1000

    initialized_memory = memory_mb()

    results = {
        "version": "v1.0.0",
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.system(),
            "processor": platform.processor(),
            "physical_cpu_cores": psutil.cpu_count(
                logical=False
            ),
            "logical_cpu_cores": psutil.cpu_count(
                logical=True
            ),
            "system_ram_gb": round(
                psutil.virtual_memory().total / 1024**3,
                2,
            ),
        },
        "startup": {
            "module_import_ms": round(import_ms, 3),
            "planner_initialization_ms": round(
                initialization_ms, 3
            ),
            "initial_process_memory_mb": round(
                initial_memory, 3
            ),
            "initialized_process_memory_mb": round(
                initialized_memory, 3
            ),
        },
        "benchmarks": [],
    }

    print("\nStartup metrics:")
    print(json.dumps(results["startup"], indent=2))

    scenarios = [
        (
            "trip_planning",
            lambda: planner.plan(
                interests="beach nightlife food",
                total_budget=20000,
                days=4,
                travelers=2,
                transport_mode="scooty",
                top_n=5,
            ),
        ),
        (
            "food_nightlife_discovery",
            lambda: planner.discover_places(
                destination="Goa",
                latitude=15.5439,
                longitude=73.7553,
                food_preferences="seafood",
                radius_km=5,
                top_n=5,
                include_nightlife=True,
            ),
        ),
        (
            "transport_discovery",
            lambda: planner.discover_transport(
                destination="Goa",
                latitude=15.5439,
                longitude=73.7553,
                category="scooty",
                radius_km=10,
                top_n=5,
                include_routes=False,
            ),
        ),
        (
            "transport_cost_comparison",
            lambda: planner.compare_transport_costs(
                destination="Goa",
                days=4,
                travelers=2,
                total_budget=20000,
            ),
        ),
        (
            "itinerary_generation",
            lambda: planner.generate_itinerary(
                destination="Jaipur",
                latitude=26.9124,
                longitude=75.7873,
                interests="history culture",
                days=3,
                daily_hours=8,
                transport_mode="taxi",
                max_attractions_per_day=4,
            ),
        ),
    ]

    for name, function in scenarios:
        result = benchmark(name, function)
        results["benchmarks"].append(result)

    results["final_process_memory_mb"] = round(
        memory_mb(), 3
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(results, file, indent=2)

    print("\n" + "=" * 60)
    print("Benchmark completed successfully.")
    print(f"Results saved to: {OUTPUT_PATH}")
    print("=" * 60)


if __name__ == "__main__":
    main()
