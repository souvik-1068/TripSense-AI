import argparse
import json
import sys

from pathlib import Path
from time import perf_counter

import numpy as np

from sqlalchemy import bindparam, text


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from services.embedding_encoder import EmbeddingEncoder

from backend.database.session import get_engine

from backend.database.spatial.queries import (
    prepare_connection,
)

from backend.database.semantic_queries import (
    build_search_statement,
)


RUNS = 5


SCENARIOS = [
    (
        "destination",
        "mountain trekking nature",
        {"max_daily_budget": 3000},
    ),

    (
        "place",
        "coffee shops cafes",
        {},
    ),

    (
        "place",
        "Delhi restaurants",
        {
            "destination_id": 21,
            "categories": ["restaurant"],
            "latitude": 28.6139,
            "longitude": 77.209,
            "radius_m": 5000,
        },
    ),
]


def collect_indexes(node):

    indexes = []

    if "Index Name" in node:

        indexes.append(
            node["Index Name"]
        )

    for child in node.get("Plans", []):

        indexes.extend(
            collect_indexes(child)
        )

    return indexes


def benchmark(connection, kind, **options):

    statement, parameters = (
        build_search_statement(
            kind,
            **options,
        )
    )

    # Warm-up query.
    connection.execute(
        statement,
        parameters,
    ).mappings().all()

    client_times = []

    for _ in range(RUNS):

        started = perf_counter()

        rows = connection.execute(
            statement,
            parameters,
        ).mappings().all()

        client_times.append(
            (perf_counter() - started) * 1000
        )

    explain = text(
        "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "
        + statement.text
    )

    if "categories" in parameters:

        explain = explain.bindparams(
            bindparam(
                "categories",
                expanding=True,
            )
        )

    server_times = []

    for _ in range(3):

        plan = connection.execute(
            explain,
            parameters,
        ).scalar_one()

        if isinstance(plan, str):

            plan = json.loads(plan)

        plan = plan[0]

        server_times.append(
            plan["Execution Time"]
        )

    return {
        "result_count": len(rows),

        "entity_ids": [
            row["entity_id"]
            for row in rows
        ],

        "client_median_ms": round(
            float(np.median(client_times)),
            3,
        ),

        "client_p95_ms": round(
            float(np.percentile(client_times, 95)),
            3,
        ),

        "server_median_ms": round(
            float(np.median(server_times)),
            3,
        ),

        "indexes": sorted(
            set(
                collect_indexes(plan["Plan"])
            )
        ),
    }


def trial_hnsw(engine, vectors):

    print("\nOPTIONAL HNSW TRIAL")

    with engine.connect() as conn:

        transaction = conn.begin()

        try:

            prepare_connection(conn)

            conn.execute(
                text("SET LOCAL lock_timeout = '5s'")
            )

            conn.execute(
                text("SET LOCAL statement_timeout = '180s'")
            )

            conn.execute(
                text("SET LOCAL maintenance_work_mem = '32MB'")
            )

            conn.execute(text("""
                CREATE INDEX idx_phase14_hnsw_trial
                ON tripsense.place_embeddings
                USING hnsw (
                    embedding extensions.vector_cosine_ops
                )
            """))

            conn.execute(
                text("SET LOCAL hnsw.ef_search = 100")
            )

            for index, (kind, query, filters) in enumerate(
                SCENARIOS
            ):

                if kind != "place":

                    continue

                options = {
                    "query_vector": vectors[index],
                    "limit": 10,
                    **filters,
                }

                exact = benchmark(
                    conn,
                    kind,
                    **options,
                )

                approximate = benchmark(
                    conn,
                    kind,
                    approximate=True,
                    **options,
                )

                expected = set(
                    exact["entity_ids"]
                )

                actual = set(
                    approximate["entity_ids"]
                )

                recall = (
                    len(expected & actual) / len(expected)
                    if expected else None
                )

                print("\nQuery:", query)

                print("Exact:", exact)

                print("Approximate:", approximate)

                print("Recall@10:", recall)

                print(
                    "HNSW selected:",
                    "idx_phase14_hnsw_trial"
                    in approximate["indexes"],
                )

        finally:

            transaction.rollback()

            print(
                "\nTrial transaction rolled back."
            )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--hnsw-trial",
        action="store_true",
    )

    arguments = parser.parse_args()

    encoder = EmbeddingEncoder()

    started = perf_counter()

    vectors = encoder.encode_queries([
        query
        for _, query, _ in SCENARIOS
    ])

    print(
        "Model initialization and batch encoding ms:",
        round(
            (perf_counter() - started) * 1000,
            3,
        ),
    )

    engine = get_engine()

    report = []

    try:

        with engine.begin() as conn:

            prepare_connection(conn)

            for index, (kind, query, filters) in enumerate(
                SCENARIOS
            ):

                semantic = benchmark(
                    conn,
                    kind,
                    mode="semantic",
                    query_vector=vectors[index],
                    limit=10,
                    **filters,
                )

                keyword = benchmark(
                    conn,
                    kind,
                    mode="keyword",
                    query_text=query,
                    limit=10,
                    **filters,
                )

                result = {
                    "kind": kind,
                    "query": query,
                    "filters": filters,
                    "semantic": semantic,
                    "keyword": keyword,
                }

                report.append(result)

                print(
                    json.dumps(
                        result,
                        indent=2,
                    )
                )

        if arguments.hnsw_trial:

            trial_hnsw(
                engine,
                vectors,
            )

    finally:

        engine.dispose()

    output = (
        ROOT / "docs/v2/semantic-search-benchmarks.json"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nReport:", output)


if __name__ == "__main__":

    main()