
# TripSense AI v1.0 — Baseline Benchmarks

## 1. Objective

Establish reproducible performance and reliability
measurements before implementing TripSense AI v2.0.

## 2. Benchmark Environment

- CPU: AMD Ryzen 7 8840HS
- Physical cores: 8
- Logical processors: 16
- RAM: 31.28 GB
- GPU: AMD Radeon 780M
- Operating system: Windows 11
- Python: Existing v1.0 environment

## 3. Regression Tests

| Test Suite | Passed | Failed | Duration |
|---|---:|---:|---:|
| Backend | Pending | Pending | Pending |
| Frontend | Pending | Pending | Pending |

## 4. Frontend Build

- Lint status: Pending
- Build status: Pending
- Build duration: Pending
- Build size: Pending

## 5. Backend Initialization

| Metric | Result |
|---|---|
| Module import time | 1923.212 ms |
| Planner initialization time | 27.970 ms |
| Initial process memory | 20.074 MiB |
| Initialized process memory | 151.238 MiB |
| Final process memory | 154.824 MiB |

## 6. Service Benchmarks

All latency measurements are in milliseconds.

| Service | First Call | Mean | Median | P95 |
|---|---:|---:|---:|---:|
| Trip planning | 8.226 | 5.705 | 5.455 | 7.648 |
| Food and nightlife | 27.526 | 10.273 | 10.310 | 11.357 |
| Transport discovery | 5.787 | 0.860 | 0.844 | 0.935 |
| Transport comparison | 1.392 | 0.732 | 0.722 | 0.792 |
| Itinerary generation | 82.518 | 57.103 | 55.383 | 65.972 |

## 7. Local API Benchmarks

All latency measurements are in milliseconds.

| Endpoint | Mean | Median | P95 |
|---|---:|---:|---:|
| /health | Pending | Pending | Pending |
| /destinations | Pending | Pending | Pending |
| /recommendations | Pending | Pending | Pending |
| /budget/estimate | Pending | Pending | Pending |
| /itinerary/generate | Pending | Pending | Pending |

Backend working-set memory: Pending

## 8. Production API Benchmarks

- Initial health response time: Pending
- Warm health response times: Pending
- Destination catalog response time: Pending
- Confirmed cold start: Unknown

## 9. Benchmark Methodology

- First-call service measurements recorded separately.
- Three warm-up calls per benchmark.
- Thirty measured executions per local scenario.
- External road routing excluded from service benchmarks.
- Local API tested without Uvicorn reload.
- Production requests limited to avoid excessive load.
- Raw service benchmark results saved as JSON.

## 10. Limitations

- Results depend on hardware and system workload.
- RSS snapshots do not represent peak memory usage.
- Services share a single planner instance.
- Thirty measurements provide preliminary latency estimates.
- Production latency includes network and hosting overhead.
- Benchmarking does not establish recommendation quality.
- Concurrent load testing is outside the current scope.

## 11. Baseline Status

Local service benchmarks reviewed.

Regression test, frontend build, local API and production API measurements remain pending verification.
