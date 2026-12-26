
# TripSense AI v2.0 — Technology Decisions

## ADR-001: Modular Monolith

Status: Accepted

Decision:
Retain one modular FastAPI backend.

Alternatives:
Microservices and independently deployed ML services.

Rationale:
Lower deployment complexity, reduced infrastructure
requirements and easier development within a zero-cost
budget.

## ADR-002: PostgreSQL Database

Status: Selected, provider feasibility pending

Decision:
Use PostgreSQL with Supabase as the proposed provider.

Alternatives:
CSV storage, SQLite and MongoDB.

Rationale:
Relational integrity, persistent user data, spatial
extensions and vector search capabilities.

## ADR-003: Geospatial and Vector Search

Status: Selected

Decision:
Use PostGIS and pgvector.

Alternatives:
Separate vector databases and application-only
geographic filtering.

Rationale:
Consolidate geographic and semantic queries within
the PostgreSQL database.

## ADR-004: Database Access and Migrations

Status: Selected

Decision:
Use SQLAlchemy, Psycopg and Alembic.

Rationale:
Maintainable database access, transaction management
and reproducible schema migrations.

## ADR-005: Separate ML Environment

Status: Accepted

Decision:
Preserve the existing Python 3.14 application
environment and use Python 3.12 for initial ML
experimentation.

Rationale:
Reduce dependency conflicts and isolate experimental
machine learning libraries.

Production Python compatibility will be verified
before introducing mandatory dependencies.

## ADR-006: Recommendation Models

Status: Accepted for evaluation

Decision:
Compare TF-IDF, BM25, semantic retrieval and hybrid
ranking.

Rationale:
Evaluate measurable relevance improvements against
the existing baseline.

Production selection will depend on held-out
evaluation and resource consumption.

## ADR-007: Semantic Embeddings

Status: Candidate selected

Decision:
Initially evaluate all-MiniLM-L6-v2.

Rationale:
Lightweight pretrained sentence embeddings suitable
for CPU-based experimentation.

Alternatives and optimized ONNX inference may be
evaluated if required.

## ADR-008: Offline ML Processing

Status: Accepted

Decision:
Perform expensive model training and catalog
embedding generation outside production.

Rationale:
Reduce production memory and CPU requirements.

Query-time inference must be separately benchmarked.

## ADR-009: Budget Prediction

Status: Conditional

Decision:
Evaluate supervised regression only after collecting
sufficient reliable observed cost data.

Rationale:
Avoid misleading predictions trained on illustrative
or fabricated prices.

Retain the deterministic estimator as fallback.

## ADR-010: Itinerary Optimization

Status: Selected for evaluation

Decision:
Evaluate Google OR-Tools against the existing
greedy and 2-opt optimizer.

Rationale:
Support more explicit routing and scheduling
constraints.

Retain heuristic fallback and solver time limits.

## ADR-011: Conversational AI

Status: Conditional

Decision:
Use a free-tier hosted LLM with structured tool
calling if feasible.

Gemini is an initial provider candidate.

Rationale:
Avoid hosting large language models on the
resource-constrained production backend.

Local LLM experimentation remains optional.

## ADR-012: Authentication

Status: Selected, provider feasibility pending

Decision:
Use Supabase Auth.

Rationale:
Avoid implementing password storage and account
authentication from scratch.

Backend authorization remains mandatory.

## ADR-013: Personalization

Status: Accepted

Decision:
Start with explicit preferences and content-based
personalization.

Rationale:
Collaborative filtering requires sufficient genuine
user interaction data.

## ADR-014: External APIs

Status: Conditional

Decision:
Evaluate Open-Meteo, OSRM and permitted
OpenStreetMap data access methods.

Rationale:
Provide useful travel features without paid APIs.

Usage policies, attribution, quotas and reliability
must be verified before production integration.

## ADR-015: Experiment Tracking

Status: Selected

Decision:
Use local MLflow when model experimentation begins.

Rationale:
Record model configurations, evaluation metrics
and reproducible experiments.

## ADR-016: CI and Containerization

Status: Selected

Decision:
Use GitHub Actions and Docker.

Rationale:
Automated regression testing and reproducible
application environments.

Introduce these tools when required.

## ADR-017: Production Deployment

Status: Conditional

Decision:
Retain Vercel and Render, with Supabase as the
proposed database and authentication provider.

Rationale:
Reuse the existing deployment architecture and
minimize infrastructure complexity.

Deployment depends on verified free-tier quotas,
dependency compatibility and resource benchmarks.

## ADR-018: Git Development Strategy

Status: Accepted

Decision:
Preserve main and the v1.0.0 release tag.

Use develop-v2 as the integration branch and
individual feature branches for each phase.

Rationale:
Protect the published production application
during incremental development.

## ADR-019: Zero-Cost Policy

Status: Accepted

Decision:
Do not enable paid services or automatic billing.

Rationale:
Maintain the INR 0 development budget.

Features that cannot operate within verified free
limits must use fallbacks, be restricted to local
development or be deferred.
