import argparse
import csv
import hashlib
import json
import math
import sys

from pathlib import Path
from statistics import mean, median
from time import perf_counter

from sqlalchemy import bindparam, text


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from backend.database.session import get_engine

from backend.database.spatial.queries import (
    prepare_connection,
)

from backend.database.semantic_queries import (
    search_embeddings,
)

from services.embedding_encoder import (
    EmbeddingEncoder,
    MODEL_NAME,
    MODEL_REVISION,
)

from services.semantic_search import (
    reciprocal_rank_fusion,
    RRF_CONSTANT,
)


DIRECTORY = ROOT / "docs/v2"

QUERIES = DIRECTORY / "semantic-evaluation-queries.json"

RUNS = DIRECTORY / "semantic-evaluation-runs.json"

JUDGMENTS = DIRECTORY / "semantic-evaluation-judgments.csv"

REPORT = DIRECTORY / "semantic-evaluation-results.json"

K = 5

CANDIDATE_LIMIT = 50

MODES = [
    "semantic",
    "keyword",
    "hybrid",
]


def load_json(path):

    return json.loads(
        path.read_text(
            encoding="utf-8-sig"
        )
    )


def write_json(path, value):

    path.write_text(
        json.dumps(
            value,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def query_checksum():

    return hashlib.sha256(
        QUERIES.read_bytes()
    ).hexdigest()


def measure(function):

    started = perf_counter()

    result = function()

    elapsed = (
        perf_counter() - started
    ) * 1000

    return result, elapsed


def filter_violations(
    results,
    filters,
    kind,
    associated_ids,
):

    violations = 0

    for item in results:

        valid = True

        if "max_daily_budget" in filters:

            valid &= (
                item["daily_budget"]
                <= filters["max_daily_budget"]
            )

        if "categories" in filters:

            categories = {
                category.lower()
                for category in filters["categories"]
            }

            valid &= (
                item["category"].lower()
                in categories
            )

        if "destination_id" in filters:

            if kind == "destination":

                valid &= (
                    item["destination_id"]
                    == filters["destination_id"]
                )

            else:

                valid &= (
                    item["place_id"]
                    in associated_ids
                )

        if "radius_m" in filters:

            valid &= (
                item["distance_m"] is not None
                and 0 <= item["distance_m"]
                <= filters["radius_m"] + 1e-6
            )

        if not valid:

            violations += 1

    return violations


def collect():

    if RUNS.exists() or JUDGMENTS.exists():

        raise FileExistsError(
            "Evaluation files already exist. "
            "Archive them before collecting again."
        )

    intents = load_json(QUERIES)

    encoder = EmbeddingEncoder()

    # Exclude one-time model loading from
    # ordinary query measurements.
    encoder.encode_queries(
        ["Travel search warmup"]
    )

    engine = get_engine()

    runs = []

    pool = {}

    try:

        with engine.begin() as conn:

            prepare_connection(conn)

            destination_ids = {
                row.destination: row.destination_id

                for row in conn.execute(
                    text("""
                        SELECT destination_id, destination
                        FROM tripsense.destinations
                    """)
                )
            }

        for intent in intents:

            kind = intent["kind"]

            filters = dict(
                intent["filters"]
            )

            scope = intent.get(
                "destination_scope"
            )

            if scope is not None:

                filters["destination_id"] = (
                    destination_ids[scope]
                )

            for language, query in intent[
                "queries"
            ].items():

                query_id = (
                    f"{intent['id']}:{language}"
                )

                embedding, encoding_ms = measure(
                    lambda: encoder.encode_queries(
                        [query]
                    )[0]
                )

                with engine.begin() as conn:

                    prepare_connection(conn)

                    semantic, semantic_ms = measure(
                        lambda: search_embeddings(
                            conn,
                            kind,
                            mode="semantic",
                            query_vector=embedding,
                            limit=CANDIDATE_LIMIT,
                            **filters,
                        )
                    )

                    keyword, keyword_ms = measure(
                        lambda: search_embeddings(
                            conn,
                            kind,
                            mode="keyword",
                            query_text=query,
                            limit=CANDIDATE_LIMIT,
                            **filters,
                        )
                    )

                    hybrid, fusion_ms = measure(
                        lambda: reciprocal_rank_fusion(
                            semantic,
                            keyword,
                            limit=K,
                        )
                    )

                    candidates = {

                        "semantic": semantic[:K],

                        "keyword": keyword[:K],

                        "hybrid": hybrid,
                    }

                    associated_ids = set()

                    if (
                        kind == "place"
                        and "destination_id" in filters
                    ):

                        place_ids = sorted({
                            item["place_id"]

                            for results in candidates.values()

                            for item in results
                        })

                        if place_ids:

                            statement = text("""
                                SELECT place_id
                                FROM tripsense.destination_places
                                WHERE destination_id = :destination_id
                                  AND place_id IN :place_ids
                            """).bindparams(
                                bindparam(
                                    "place_ids",
                                    expanding=True,
                                )
                            )

                            associated_ids = set(
                                conn.execute(
                                    statement,
                                    {
                                        "destination_id":
                                            filters["destination_id"],

                                        "place_ids": place_ids,
                                    },
                                ).scalars()
                            )

                timings = {

                    "semantic": {
                        "database_ms": semantic_ms,
                        "measured_work_ms":
                            encoding_ms + semantic_ms,
                    },

                    "keyword": {
                        "database_ms": keyword_ms,
                        "measured_work_ms": keyword_ms,
                    },

                    "hybrid": {
                        "database_ms":
                            semantic_ms + keyword_ms,

                        "measured_work_ms":
                            encoding_ms
                            + semantic_ms
                            + keyword_ms
                            + fusion_ms,
                    },
                }

                record = {

                    "query_id": query_id,

                    "intent_id": intent["id"],

                    "language": language,

                    "query": query,

                    "kind": kind,

                    "filters": filters,

                    "encoding_ms": encoding_ms,

                    "modes": {},
                }

                for mode, results in candidates.items():

                    identities = []

                    for item in results:

                        identity = item["document_id"]

                        identities.append(identity)

                        key = (
                            intent["id"],
                            identity,
                        )

                        judgment = {
                            "intent_id": intent["id"],
                            "criteria": intent["criteria"],
                            "document_id": identity,
                            "document_text": item["document_text"],
                            "relevance": "",
                            "notes": "",
                        }

                        if (
                            key in pool
                            and pool[key]["document_text"]
                            != judgment["document_text"]
                        ):

                            raise RuntimeError(
                                "Inconsistent document content."
                            )

                        pool[key] = judgment

                    record["modes"][mode] = {

                        "document_ids": identities,

                        "result_count": len(results),

                        "filter_violations":
                            filter_violations(
                                results,
                                filters,
                                kind,
                                associated_ids,
                            ),

                        **timings[mode],
                    }

                runs.append(record)

                print(
                    f"[PASS] {query_id}",
                    flush=True,
                )

    finally:

        engine.dispose()

    write_json(
        RUNS,
        {
            "model": MODEL_NAME,
            "model_revision": MODEL_REVISION,
            "query_checksum": query_checksum(),
            "k": K,
            "candidate_limit": CANDIDATE_LIMIT,
            "rrf_constant": RRF_CONSTANT,
            "runs": runs,
        },
    )

    with JUDGMENTS.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "intent_id",
                "criteria",
                "document_id",
                "document_text",
                "relevance",
                "notes",
            ],
        )

        writer.writeheader()

        for key in sorted(pool):

            writer.writerow(pool[key])

    print("\nQueries evaluated:", len(runs))

    print("Judgments required:", len(pool))

    print("Runs:", RUNS)

    print("Judgments:", JUDGMENTS)


def calculate_metrics(
    ranked_ids,
    judgments,
    k=K,
):

    ranked_ids = ranked_ids[:k]

    if len(ranked_ids) != len(
        set(ranked_ids)
    ):

        raise ValueError(
            "Duplicate ranked document identities."
        )

    grades = [
        judgments[identity]
        for identity in ranked_ids
    ]

    relevant = sum(
        grade > 0
        for grade in grades
    )

    total_relevant = sum(
        grade > 0
        for grade in judgments.values()
    )

    reciprocal_rank = next(
        (
            1 / rank

            for rank, grade in enumerate(
                grades,
                1,
            )

            if grade > 0
        ),
        0.0,
    )

    def dcg(values):

        return sum(
            (2**grade - 1)
            / math.log2(index + 2)

            for index, grade in enumerate(
                values[:k]
            )
        )

    ideal = dcg(
        sorted(
            judgments.values(),
            reverse=True,
        )
    )

    return {

        "precision_at_k":
            relevant / k,

        "pooled_recall_at_k": (
            relevant / total_relevant
            if total_relevant
            else None
        ),

        "mrr_at_k":
            reciprocal_rank,

        "ndcg_at_k": (
            dcg(grades) / ideal
            if ideal
            else None
        ),
    }


def load_judgments():

    labels = {}

    with JUDGMENTS.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        for row in csv.DictReader(file):

            raw = row["relevance"].strip()

            if raw not in {"0", "1", "2"}:

                raise ValueError(
                    "Missing or invalid relevance label: "
                    f"{row['intent_id']} / "
                    f"{row['document_id']}"
                )

            key = (
                row["intent_id"],
                row["document_id"],
            )

            if key in labels:

                raise ValueError(
                    f"Duplicate judgment: {key}"
                )

            labels[key] = int(raw)

    return labels


def mean_defined(values):

    valid = [
        value
        for value in values
        if value is not None
    ]

    return (
        round(mean(valid), 4)
        if valid
        else None
    )


def summarize(records):

    summary = {}

    for mode in MODES:

        selected = [
            row
            for row in records
            if row["mode"] == mode
        ]

        if not selected:

            continue

        returned = sum(
            row["result_count"]
            for row in selected
        )

        violations = sum(
            row["filter_violations"]
            for row in selected
        )

        summary[mode] = {

            "queries": len(selected),

            "precision_at_5": mean_defined([
                row["precision_at_k"]
                for row in selected
            ]),

            "pooled_recall_at_5": mean_defined([
                row["pooled_recall_at_k"]
                for row in selected
            ]),

            "mrr_at_5": mean_defined([
                row["mrr_at_k"]
                for row in selected
            ]),

            "ndcg_at_5": mean_defined([
                row["ndcg_at_k"]
                for row in selected
            ]),

            "median_database_ms": round(
                median(
                    row["database_ms"]
                    for row in selected
                ),
                3,
            ),

            "median_measured_work_ms": round(
                median(
                    row["measured_work_ms"]
                    for row in selected
                ),
                3,
            ),

            "returned_results": returned,

            "filter_violations": violations,

            "filter_compliance_percent": (
                round(
                    (returned - violations)
                    / returned
                    * 100,
                    2,
                )
                if returned
                else None
            ),

            "empty_queries": sum(
                row["result_count"] == 0
                for row in selected
            ),

            "undefined_recall_queries": sum(
                row["pooled_recall_at_k"] is None
                for row in selected
            ),
        }

    return summary


def score():

    data = load_json(RUNS)

    if data["query_checksum"] != query_checksum():

        raise RuntimeError(
            "Evaluation queries changed after collection."
        )

    if data["k"] != K:

        raise RuntimeError(
            "Evaluation cutoff changed."
        )

    labels = load_judgments()

    expected = {
        (
            run["intent_id"],
            identity,
        )

        for run in data["runs"]

        for result in run["modes"].values()

        for identity in result["document_ids"]
    }

    if set(labels) != expected:

        raise ValueError(
            "Judgment identities do not match the pool."
        )

    records = []

    for run in data["runs"]:

        judgments = {
            identity: grade

            for (intent_id, identity), grade
            in labels.items()

            if intent_id == run["intent_id"]
        }

        for mode, result in run["modes"].items():

            metrics = calculate_metrics(
                result["document_ids"],
                judgments,
            )

            records.append({
                "query_id": run["query_id"],
                "language": run["language"],
                "kind": run["kind"],
                "mode": mode,
                **metrics,
                **result,
            })

    report = {

        "k": K,

        "model": data["model"],

        "model_revision": data["model_revision"],

        "candidate_limit": data["candidate_limit"],

        "rrf_constant": data["rrf_constant"],

        "judgments": len(labels),

        "overall": summarize(records),

        "by_language": {
            language: summarize([
                row
                for row in records
                if row["language"] == language
            ])
            for language in ("en", "hi", "bn")
        },

        "by_document_type": {
            kind: summarize([
                row
                for row in records
                if row["kind"] == kind
            ])
            for kind in ("destination", "place")
        },

        "per_query": records,
    }

    write_json(REPORT, report)

    print("\nOVERALL RETRIEVAL RESULTS")

    print(json.dumps(
        report["overall"],
        indent=2,
    ))

    print("\nReport:", REPORT)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    action = parser.add_mutually_exclusive_group(
        required=True
    )

    action.add_argument(
        "--collect",
        action="store_true",
    )

    action.add_argument(
        "--score",
        action="store_true",
    )

    arguments = parser.parse_args()

    if arguments.collect:

        collect()

    else:

        score()