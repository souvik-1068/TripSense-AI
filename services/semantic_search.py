from backend.database.session import get_engine

from backend.database.spatial.queries import (
    prepare_connection,
)

from backend.database.spatial.validators import (
    validate_limit,
)

from backend.database.semantic_queries import (
    build_scope,
    search_embeddings,
    validate_query,
)

from services.embedding_encoder import (
    EmbeddingEncoder,
)


RRF_CONSTANT = 60


def reciprocal_rank_fusion(
    semantic_results,
    keyword_results,
    limit=10,
    k=RRF_CONSTANT,
):

    validate_limit(limit)

    if (
        isinstance(k, bool)
        or not isinstance(k, int)
        or k <= 0
    ):

        raise ValueError(
            "RRF constant must be a positive integer."
        )

    combined = {}

    for channel, results in [
        ("semantic", semantic_results),
        ("keyword", keyword_results),
    ]:

        seen = set()

        for rank, item in enumerate(
            results,
            1,
        ):

            identity = item["document_id"]

            if identity in seen:

                raise ValueError(
                    f"Duplicate result: {identity}"
                )

            seen.add(identity)

            if identity not in combined:

                combined[identity] = {

                    **item,

                    "semantic_rank": None,

                    "keyword_rank": None,

                    "semantic_score": None,

                    "keyword_score": None,

                    "rrf_score": 0.0,
                }

            record = combined[identity]

            record[f"{channel}_rank"] = rank

            record[f"{channel}_score"] = (
                item.get(f"{channel}_score")
            )

            record["rrf_score"] += (
                1 / (k + rank)
            )

    ranked = sorted(
        combined.values(),
        key=lambda item: (
            -item["rrf_score"],
            item["document_id"],
        ),
    )

    return ranked[:limit]


class SemanticSearchService:

    def __init__(
        self,
        encoder=None,
        engine=None,
    ):

        self.encoder = (
            encoder
            if encoder is not None
            else EmbeddingEncoder()
        )

        self.engine = engine

    def search(
        self,
        query,
        *,
        kind="destination",
        mode="hybrid",
        limit=10,
        **filters,
    ):

        query = validate_query(query)

        validate_limit(limit)

        if limit > 100:

            raise ValueError(
                "Search limit cannot exceed 100."
            )

        if mode not in (
            "semantic",
            "keyword",
            "hybrid",
        ):

            raise ValueError(
                "Unsupported search mode."
            )

        # Validate filters before model inference.
        build_scope(
            kind,
            **filters,
        )

        query_vector = None

        if mode in ("semantic", "hybrid"):

            query_vector = (
                self.encoder.encode_queries(
                    [query]
                )[0]
            )

        candidate_limit = (
            max(50, limit * 3)
            if mode == "hybrid"
            else limit
        )

        engine = (
            self.engine
            if self.engine is not None
            else get_engine()
        )

        semantic_results = []

        keyword_results = []

        with engine.begin() as connection:

            prepare_connection(connection)

            if mode in ("semantic", "hybrid"):

                semantic_results = search_embeddings(
                    connection,
                    kind,
                    mode="semantic",
                    query_vector=query_vector,
                    limit=candidate_limit,
                    **filters,
                )

            if mode in ("keyword", "hybrid"):

                keyword_results = search_embeddings(
                    connection,
                    kind,
                    mode="keyword",
                    query_text=query,
                    limit=candidate_limit,
                    **filters,
                )

        if mode == "semantic":

            results = semantic_results

        elif mode == "keyword":

            results = keyword_results

        else:

            results = reciprocal_rank_fusion(
                semantic_results,
                keyword_results,
                limit=limit,
            )

        return {
            "query": query,
            "document_type": kind,
            "mode": mode,
            "result_count": len(results),
            "filters": filters,
            "results": results,
        }