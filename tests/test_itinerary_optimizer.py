import json
from copy import deepcopy
import numpy as np
import pandas as pd
import pytest

from services.itinerary_optimizer import (
    ItineraryOptimizer
)


@pytest.fixture
def optimizer():

    return ItineraryOptimizer()


@pytest.fixture
def sample_coordinates():

    return np.array([
        [26.9124, 75.7873],
        [26.9230, 75.8267],
        [26.9258, 75.8237],
        [26.9855, 75.8513]
    ])


@pytest.fixture
def sample_matrix():

    return np.array([
        [0, 3, 4, 5],
        [3, 0, 5, 4],
        [4, 5, 0, 3],
        [5, 4, 3, 0]
    ], dtype=float)


def assert_valid_closed_route(
    route,
    location_count,
    start_index=0
):

    assert len(route) == location_count + 1

    assert route[0] == start_index

    assert route[-1] == start_index

    assert sorted(route[:-1]) == list(
        range(location_count)
    )

def test_attraction_dataset_loads(optimizer):

    assert not optimizer.df.empty

    assert optimizer.available_destinations()


def test_case_insensitive_destination(optimizer):

    first = optimizer.get_attractions("Jaipur")

    second = optimizer.get_attractions("  jAiPuR  ")

    assert not first.empty

    pd.testing.assert_frame_equal(
        first,
        second
    )


def test_unsupported_destination(optimizer):

    result = optimizer.get_attractions(
        "UnknownDestinationXYZ"
    )

    assert result.empty


@pytest.mark.parametrize(
    "destination",
    ["", "   ", None, 123]
)
def test_invalid_destination(
    optimizer,
    destination
):

    with pytest.raises(ValueError):

        optimizer.get_attractions(destination)


@pytest.mark.parametrize(
    "column,value",
    [
        ("latitude", 91),
        ("longitude", 181),
        ("latitude", np.nan),
        ("estimated_visit_minutes", 0),
        ("estimated_visit_minutes", -30),
        ("estimated_visit_minutes", 30.5),
        ("metadata_score", -0.1),
        ("metadata_score", 1.1),
        ("name", ""),
        ("place_id", None)
    ]
)
def test_invalid_dataset_values(
    optimizer,
    tmp_path,
    column,
    value
):

    data = optimizer.get_attractions(
        "Jaipur"
    ).head(3).copy()

    data[column] = data[column].astype(object)

    data.loc[data.index[0], column] = value

    path = tmp_path / "invalid_attractions.csv"

    data.to_csv(path, index=False)

    with pytest.raises(ValueError):

        ItineraryOptimizer(path)


def test_duplicate_attraction_ids(
    optimizer,
    tmp_path
):

    data = optimizer.get_attractions(
        "Jaipur"
    ).head(3)

    duplicated = pd.concat(
        [data, data.iloc[[0]]],
        ignore_index=True
    )

    path = tmp_path / "duplicates.csv"

    duplicated.to_csv(path, index=False)

    with pytest.raises(ValueError):

        ItineraryOptimizer(path)


def test_missing_dataset_column(
    optimizer,
    tmp_path
):

    data = optimizer.get_attractions(
        "Jaipur"
    ).head(3)

    path = tmp_path / "missing_column.csv"

    data.drop(
        columns=["latitude"]
    ).to_csv(
        path,
        index=False
    )

    with pytest.raises(ValueError):

        ItineraryOptimizer(path)


def test_known_haversine_distance():

    coordinates = [
        [0, 0],
        [0, 1]
    ]

    matrix = ItineraryOptimizer.build_distance_matrix(
        coordinates
    )

    assert matrix[0, 1] == pytest.approx(
        111.1949,
        abs=0.001
    )


def test_distance_matrix_properties(
    sample_coordinates
):

    matrix = ItineraryOptimizer.build_distance_matrix(
        sample_coordinates
    )

    assert matrix.shape == (4, 4)

    assert np.allclose(
        matrix,
        matrix.T
    )

    assert np.allclose(
        np.diag(matrix),
        0
    )

    assert np.isfinite(matrix).all()

    assert (matrix >= 0).all()


def test_identical_coordinates():

    matrix = ItineraryOptimizer.build_distance_matrix([
        [26.9, 75.8],
        [26.9, 75.8]
    ])

    assert np.allclose(matrix, 0)


def test_single_coordinate():

    matrix = ItineraryOptimizer.build_distance_matrix([
        [26.9, 75.8]
    ])

    assert matrix.shape == (1, 1)

    assert matrix[0, 0] == 0


@pytest.mark.parametrize(
    "coordinates",
    [
        [],
        [26.9, 75.8],
        [[26.9]],
        [[26.9, 75.8, 10]],
        [[91, 75.8]],
        [[26.9, 181]],
        [[np.nan, 75.8]],
        [[26.9, np.inf]],
        [["invalid", 75.8]],
        [[True, 75.8]]
    ]
)
def test_invalid_coordinates(coordinates):

    with pytest.raises(ValueError):

        ItineraryOptimizer.build_distance_matrix(
            coordinates
        )


@pytest.mark.parametrize(
    "matrix",
    [
        [],
        [[0, 1, 2], [1, 0, 2]],
        [[1, 2], [2, 0]],
        [[0, -1], [-1, 0]],
        [[0, 2], [3, 0]],
        [[0, np.nan], [np.nan, 0]],
        [[0, np.inf], [np.inf, 0]]
    ]
)
def test_invalid_distance_matrix(matrix):

    with pytest.raises(ValueError):

        ItineraryOptimizer.validate_distance_matrix(
            matrix
        )

def test_original_order_route(sample_matrix):

    route = ItineraryOptimizer.original_order_route(
        sample_matrix
    )

    assert route == [0, 1, 2, 3, 0]

    distance = ItineraryOptimizer.calculate_route_distance(
        sample_matrix,
        route
    )

    assert distance == pytest.approx(16)


def test_nearest_neighbor_route(sample_matrix):

    route = ItineraryOptimizer.nearest_neighbor(
        sample_matrix
    )

    assert route == [0, 1, 3, 2, 0]

    assert_valid_closed_route(route, 4)

    distance = ItineraryOptimizer.calculate_route_distance(
        sample_matrix,
        route
    )

    assert distance == pytest.approx(14)


def test_nearest_neighbor_open_route(sample_matrix):

    route = ItineraryOptimizer.nearest_neighbor(
        sample_matrix,
        return_to_start=False
    )

    assert route == [0, 1, 3, 2]

    assert len(set(route)) == 4


def test_alternative_start_location(sample_matrix):

    route = ItineraryOptimizer.nearest_neighbor(
        sample_matrix,
        start_index=2
    )

    assert_valid_closed_route(
        route,
        location_count=4,
        start_index=2
    )


def test_nearest_neighbor_tie_breaking():

    matrix = np.ones((4, 4))

    np.fill_diagonal(matrix, 0)

    route = ItineraryOptimizer.nearest_neighbor(
        matrix
    )

    assert route == [0, 1, 2, 3, 0]


@pytest.mark.parametrize(
    "start_index",
    [-1, 4, 1.5, True]
)
def test_invalid_start_index(
    sample_matrix,
    start_index
):

    with pytest.raises(ValueError):

        ItineraryOptimizer.nearest_neighbor(
            sample_matrix,
            start_index=start_index
        ) 

def test_exact_tsp_known_optimum(sample_matrix):

    result = ItineraryOptimizer.exact_tsp(
        sample_matrix
    )

    assert result["distance_km"] == pytest.approx(14)

    assert result["evaluated_routes"] == 6

    assert result["optimal"] is True

    assert_valid_closed_route(
        result["route"],
        4
    )


def test_exact_tsp_single_location():

    result = ItineraryOptimizer.exact_tsp(
        [[0]]
    )

    assert result["route"] == [0, 0]

    assert result["distance_km"] == 0


def test_exact_tsp_resource_limit():

    matrix = np.ones((10, 10))

    np.fill_diagonal(matrix, 0)

    with pytest.raises(ValueError):

        ItineraryOptimizer.exact_tsp(matrix)


def test_exact_tsp_alternative_start(
    sample_matrix
):

    result = ItineraryOptimizer.exact_tsp(
        sample_matrix,
        start_index=2
    )

    assert_valid_closed_route(
        result["route"],
        location_count=4,
        start_index=2
    )

    assert result["distance_km"] == pytest.approx(14)

def test_two_opt_improves_route(sample_matrix):

    result = ItineraryOptimizer.two_opt(
        sample_matrix,
        [0, 1, 2, 3, 0]
    )

    assert result["initial_distance_km"] == (
        pytest.approx(16)
    )

    assert result["distance_km"] == pytest.approx(14)

    assert result["distance_saved_km"] == (
        pytest.approx(2)
    )

    assert result["improvement_percentage"] == (
        pytest.approx(12.5)
    )

    assert_valid_closed_route(
        result["route"],
        4
    )


def test_two_opt_preserves_optimal_route(
    sample_matrix
):

    result = ItineraryOptimizer.two_opt(
        sample_matrix,
        [0, 1, 3, 2, 0]
    )

    assert result["distance_km"] == pytest.approx(14)

    assert result["iterations"] == 0

    assert result["converged"] is True


def test_two_opt_convergence_history(
    sample_matrix
):

    result = ItineraryOptimizer.two_opt(
        sample_matrix,
        [0, 1, 2, 3, 0]
    )

    history = result["history"]

    assert len(history) == result["iterations"] + 1

    assert history[0] == pytest.approx(16)

    assert history[-1] == pytest.approx(14)

    assert all(
        current <= previous
        for previous, current in zip(
            history,
            history[1:]
        )
    )


def test_two_opt_does_not_modify_input(
    sample_matrix
):

    route = [0, 1, 2, 3, 0]

    original_route = route.copy()

    original_matrix = sample_matrix.copy()

    ItineraryOptimizer.two_opt(
        sample_matrix,
        route
    )

    assert route == original_route

    np.testing.assert_array_equal(
        sample_matrix,
        original_matrix
    )


def test_two_opt_identical_locations():

    matrix = np.zeros((4, 4))

    result = ItineraryOptimizer.two_opt(
        matrix,
        [0, 1, 2, 3, 0]
    )

    assert result["distance_km"] == 0

    assert result["iterations"] == 0


@pytest.mark.parametrize(
    "route",
    [
        [],
        [0, 1, 2, 3],
        [0, 1, 1, 3, 0],
        [0, 1, 2, 4, 0],
        [0, 1, 2, 3, 1],
        [0, 1, 2.5, 3, 0]
    ]
)
def test_two_opt_invalid_routes(
    sample_matrix,
    route
):

    with pytest.raises(ValueError):

        ItineraryOptimizer.two_opt(
            sample_matrix,
            route
        )


@pytest.mark.parametrize(
    "max_iterations",
    [0, -1, 1.5, True]
)
def test_two_opt_invalid_iteration_limit(
    sample_matrix,
    max_iterations
):

    with pytest.raises(ValueError):

        ItineraryOptimizer.two_opt(
            sample_matrix,
            [0, 1, 2, 3, 0],
            max_iterations=max_iterations
        )

@pytest.mark.parametrize(
    "algorithm",
    [
        "original_order",
        "nearest_neighbor",
        "nearest_neighbor_2opt",
        "exact_tsp"
    ]
)
def test_supported_optimization_algorithms(
    sample_coordinates,
    algorithm
):

    result = ItineraryOptimizer.optimize_route(
        sample_coordinates,
        algorithm=algorithm
    )

    assert result["algorithm"] == algorithm

    assert result["distance_type"] == "great_circle"

    assert result["optimized_distance_km"] >= 0

    assert_valid_closed_route(
        result["optimized_route"],
        len(sample_coordinates)
    )

    assert result["optimality_guaranteed"] == (
        algorithm == "exact_tsp"
    )


def test_default_algorithm(sample_coordinates):

    result = ItineraryOptimizer.optimize_route(
        sample_coordinates
    )

    assert result["algorithm"] == (
        "nearest_neighbor_2opt"
    )


def test_invalid_algorithm(sample_coordinates):

    with pytest.raises(ValueError):

        ItineraryOptimizer.optimize_route(
            sample_coordinates,
            algorithm="invalid"
        )


@pytest.mark.parametrize("seed", [42, 43, 44, 45, 46])
def test_heuristic_vs_exact_solution(seed):

    rng = np.random.default_rng(seed)

    coordinates = rng.uniform(
        low=[26.8, 75.7],
        high=[27.0, 75.9],
        size=(7, 2)
    )

    matrix = ItineraryOptimizer.build_distance_matrix(
        coordinates
    )

    nn_route = ItineraryOptimizer.nearest_neighbor(
        matrix
    )

    nn_distance = (
        ItineraryOptimizer.calculate_route_distance(
            matrix,
            nn_route
        )
    )

    improved = ItineraryOptimizer.two_opt(
        matrix,
        nn_route
    )

    exact = ItineraryOptimizer.exact_tsp(
        matrix
    )

    tolerance = 1e-8

    assert exact["distance_km"] <= (
        improved["distance_km"] + tolerance
    )

    assert improved["distance_km"] <= (
        nn_distance + tolerance
    )


def test_optimality_gap():

    assert ItineraryOptimizer.optimality_gap(
        15,
        12
    ) == pytest.approx(25)

    assert ItineraryOptimizer.optimality_gap(
        10,
        10
    ) == 0

    assert ItineraryOptimizer.optimality_gap(
        0,
        0
    ) == 0


def test_deterministic_optimization(
    sample_coordinates
):

    first = ItineraryOptimizer.optimize_route(
        sample_coordinates
    )

    second = ItineraryOptimizer.optimize_route(
        sample_coordinates
    )

    assert first == second

@pytest.fixture
def controlled_optimizer(tmp_path):

    data = pd.DataFrame([
        {
            "place_id": "fort_1",
            "destination": "TestCity",
            "name": "Historic Fort",
            "category": "fort",
            "latitude": 26.9,
            "longitude": 75.8,
            "interest_tags": "history heritage architecture",
            "combined_features": "fort history heritage architecture",
            "estimated_visit_minutes": 120,
            "metadata_score": 1.0
        },
        {
            "place_id": "park_1",
            "destination": "TestCity",
            "name": "Nature Park",
            "category": "park",
            "latitude": 26.91,
            "longitude": 75.8,
            "interest_tags": "nature relaxation outdoors",
            "combined_features": "park nature relaxation outdoors",
            "estimated_visit_minutes": 60,
            "metadata_score": 0.7
        },
        {
            "place_id": "museum_1",
            "destination": "TestCity",
            "name": "History Museum",
            "category": "museum",
            "latitude": 26.92,
            "longitude": 75.8,
            "interest_tags": "history culture art",
            "combined_features": "museum history culture art",
            "estimated_visit_minutes": 90,
            "metadata_score": 0.8
        },
        {
            "place_id": "viewpoint_1",
            "destination": "TestCity",
            "name": "Distant Viewpoint",
            "category": "viewpoint",
            "latitude": 27.2,
            "longitude": 75.8,
            "interest_tags": "nature photography scenery",
            "combined_features": "viewpoint nature photography scenery",
            "estimated_visit_minutes": 30,
            "metadata_score": 0.5
        }
    ])

    path = tmp_path / "controlled_attractions.csv"

    data.to_csv(path, index=False)

    return ItineraryOptimizer(path)


@pytest.fixture
def ranked_candidates(controlled_optimizer):

    return controlled_optimizer.rank_attractions(
        destination="TestCity",
        latitude=26.9,
        longitude=75.8,
        ranking_method="distance",
        radius_km=10,
        top_n=10
    )



def test_content_ranking_matches_interests(
    controlled_optimizer
):

    result = controlled_optimizer.rank_attractions(
        destination="TestCity",
        latitude=26.9,
        longitude=75.8,
        interests="history heritage architecture",
        ranking_method="content",
        radius_km=10
    )

    assert result.iloc[0]["place_id"] == "fort_1"

    assert set(result["place_id"]) == {
        "fort_1",
        "museum_1"
    }

    assert (result["text_score"] > 0).all()


def test_distance_ranking(ranked_candidates):

    assert ranked_candidates["place_id"].tolist() == [
        "fort_1",
        "park_1",
        "museum_1"
    ]

    assert ranked_candidates[
        "distance_km"
    ].is_monotonic_increasing


def test_radius_filtering(controlled_optimizer):

    result = controlled_optimizer.rank_attractions(
        destination="TestCity",
        latitude=26.9,
        longitude=75.8,
        radius_km=1,
        ranking_method="distance"
    )

    assert result["place_id"].tolist() == [
        "fort_1"
    ]

    assert (result["distance_km"] <= 1).all()


def test_hybrid_score_calculation(
    controlled_optimizer
):

    result = controlled_optimizer.rank_attractions(
        destination="TestCity",
        latitude=26.9,
        longitude=75.8,
        interests="history",
        text_weight=0.8,
        ranking_method="hybrid"
    )

    assert not result.empty

    expected_scores = (
        0.8 * result["text_score"]
        + 0.2 * result["proximity_score"]
    )

    np.testing.assert_allclose(
        result["final_score"],
        expected_scores,
        atol=1e-6
    )


def test_ranking_score_bounds(ranked_candidates):

    for column in [
        "text_score",
        "proximity_score",
        "final_score"
    ]:

        assert ranked_candidates[
            column
        ].between(0, 1).all()


def test_ranking_top_n(controlled_optimizer):

    result = controlled_optimizer.rank_attractions(
        destination="TestCity",
        latitude=26.9,
        longitude=75.8,
        ranking_method="distance",
        top_n=2
    )

    assert len(result) == 2


def test_empty_interests_distance_fallback(
    controlled_optimizer
):

    result = controlled_optimizer.rank_attractions(
        destination="TestCity",
        latitude=26.9,
        longitude=75.8,
        interests="",
        ranking_method="hybrid"
    )

    assert not result.empty

    assert set(result["ranking_method"]) == {
        "distance"
    }


@pytest.mark.parametrize(
    "require_match,expected_empty",
    [
        (True, True),
        (False, False)
    ]
)
def test_unknown_interest_handling(
    controlled_optimizer,
    require_match,
    expected_empty
):

    result = controlled_optimizer.rank_attractions(
        destination="TestCity",
        latitude=26.9,
        longitude=75.8,
        interests="zzunknowninterestzz",
        ranking_method="hybrid",
        require_text_match=require_match
    )

    assert result.empty == expected_empty

    if not expected_empty:

        assert set(result["ranking_method"]) == {
            "distance"
        }


def test_ranking_determinism(controlled_optimizer):

    arguments = {
        "destination": "TestCity",
        "latitude": 26.9,
        "longitude": 75.8,
        "interests": "history nature",
        "ranking_method": "hybrid"
    }

    first = controlled_optimizer.rank_attractions(
        **arguments
    )

    second = controlled_optimizer.rank_attractions(
        **arguments
    )

    pd.testing.assert_frame_equal(first, second)


@pytest.mark.parametrize(
    "invalid",
    [
        {"destination": ""},
        {"latitude": 91},
        {"longitude": 181},
        {"interests": None},
        {"radius_km": 0},
        {"radius_km": -5},
        {"radius_km": np.inf},
        {"top_n": 0},
        {"top_n": 2.5},
        {"top_n": True},
        {"text_weight": -0.1},
        {"text_weight": 1.1},
        {"ranking_method": "invalid"},
        {"require_text_match": "yes"},
        {
            "ranking_method": "content",
            "interests": ""
        }
    ]
)
def test_invalid_ranking_parameters(
    controlled_optimizer,
    invalid
):

    arguments = {
        "destination": "TestCity",
        "latitude": 26.9,
        "longitude": 75.8,
        "interests": "history"
    }

    arguments.update(invalid)

    with pytest.raises(ValueError):

        controlled_optimizer.rank_attractions(
            **arguments
        )


@pytest.mark.parametrize(
    "mode,expected",
    [
        ("walking", 90),
        ("scooty", 21),
        ("taxi", 23),
        ("public", 38)
    ]
)
def test_travel_time_estimation(mode, expected):

    actual = ItineraryOptimizer.estimate_travel_minutes(
        distance_km=5,
        transport_mode=mode
    )

    assert actual == expected


@pytest.mark.parametrize(
    "mode",
    ["walking", "scooty", "taxi", "public"]
)
def test_zero_distance_travel_time(mode):

    assert ItineraryOptimizer.estimate_travel_minutes(
        distance_km=0,
        transport_mode=mode
    ) == 0


@pytest.mark.parametrize(
    "distance,mode",
    [
        (-1, "taxi"),
        (np.nan, "taxi"),
        (np.inf, "taxi"),
        (True, "taxi"),
        ("5", "taxi"),
        (5, "airplane"),
        (5, None)
    ]
)
def test_invalid_travel_time_inputs(distance, mode):

    with pytest.raises(ValueError):

        ItineraryOptimizer.estimate_travel_minutes(
            distance_km=distance,
            transport_mode=mode
        )


@pytest.mark.parametrize(
    "mode",
    ["walking", "scooty", "taxi", "public"]
)
def test_travel_time_matrix(sample_matrix, mode):

    result = ItineraryOptimizer.build_travel_time_matrix(
        sample_matrix,
        transport_mode=mode
    )

    expected = np.array([
        [
            ItineraryOptimizer.estimate_travel_minutes(
                distance,
                transport_mode=mode
            )
            for distance in row
        ]
        for row in sample_matrix
    ])

    np.testing.assert_array_equal(
        result,
        expected
    )

    assert np.array_equal(result, result.T)

    assert np.all(np.diag(result) == 0)

    assert np.issubdtype(result.dtype, np.integer)

@pytest.mark.parametrize(
    "mode,expected",
    [
        ("walking", 90),
        ("scooty", 21),
        ("taxi", 23),
        ("public", 38)
    ]
)
def test_travel_time_estimation(mode, expected):

    actual = ItineraryOptimizer.estimate_travel_minutes(
        distance_km=5,
        transport_mode=mode
    )

    assert actual == expected


@pytest.mark.parametrize(
    "mode",
    ["walking", "scooty", "taxi", "public"]
)
def test_zero_distance_travel_time(mode):

    assert ItineraryOptimizer.estimate_travel_minutes(
        distance_km=0,
        transport_mode=mode
    ) == 0


@pytest.mark.parametrize(
    "distance,mode",
    [
        (-1, "taxi"),
        (np.nan, "taxi"),
        (np.inf, "taxi"),
        (True, "taxi"),
        ("5", "taxi"),
        (5, "airplane"),
        (5, None)
    ]
)
def test_invalid_travel_time_inputs(distance, mode):

    with pytest.raises(ValueError):

        ItineraryOptimizer.estimate_travel_minutes(
            distance_km=distance,
            transport_mode=mode
        )


@pytest.mark.parametrize(
    "mode",
    ["walking", "scooty", "taxi", "public"]
)
def test_travel_time_matrix(sample_matrix, mode):

    result = ItineraryOptimizer.build_travel_time_matrix(
        sample_matrix,
        transport_mode=mode
    )

    expected = np.array([
        [
            ItineraryOptimizer.estimate_travel_minutes(
                distance,
                transport_mode=mode
            )
            for distance in row
        ]
        for row in sample_matrix
    ])

    np.testing.assert_array_equal(
        result,
        expected
    )

    assert np.array_equal(result, result.T)

    assert np.all(np.diag(result) == 0)

    assert np.issubdtype(result.dtype, np.integer)


def test_multiday_allocation_constraints(
    controlled_optimizer,
    ranked_candidates
):

    result = controlled_optimizer.allocate_attractions(
        candidates=ranked_candidates,
        latitude=26.9,
        longitude=75.8,
        days=2,
        daily_minutes=480,
        max_attractions_per_day=2,
        break_minutes=60,
        transport_mode="taxi"
    )

    assert len(result["daily_allocations"]) == 2

    assert result["scheduled_count"] == 3

    assert result["unscheduled_count"] == 0

    scheduled_ids = []

    for day in result["daily_allocations"]:

        assert len(day["attractions"]) <= 2

        assert day["feasibility"]["feasible"] is True

        assert day["feasibility"]["total_minutes"] <= 480

        scheduled_ids.extend(
            attraction["place_id"]
            for attraction in day["attractions"]
        )

        assert [
            attraction["visit_order"]
            for attraction in day["attractions"]
        ] == list(
            range(1, len(day["attractions"]) + 1)
        )

    assert len(scheduled_ids) == len(set(scheduled_ids))

    assert set(scheduled_ids) == set(
        ranked_candidates["place_id"]
    )


def test_allocation_candidate_partition(
    controlled_optimizer,
    ranked_candidates
):

    result = controlled_optimizer.allocate_attractions(
        candidates=ranked_candidates,
        latitude=26.9,
        longitude=75.8,
        days=1,
        max_attractions_per_day=1
    )

    scheduled_ids = {
        attraction["place_id"]
        for day in result["daily_allocations"]
        for attraction in day["attractions"]
    }

    unscheduled_ids = {
        attraction["place_id"]
        for attraction in result["unscheduled_attractions"]
    }

    assert scheduled_ids == {"fort_1"}

    assert not scheduled_ids & unscheduled_ids

    assert scheduled_ids | unscheduled_ids == set(
        ranked_candidates["place_id"]
    )

    assert result["scheduled_count"] == 1

    assert result["unscheduled_count"] == 2


def test_allocation_insufficient_time(
    controlled_optimizer,
    ranked_candidates
):

    result = controlled_optimizer.allocate_attractions(
        candidates=ranked_candidates,
        latitude=26.9,
        longitude=75.8,
        days=2,
        daily_minutes=30,
        break_minutes=0
    )

    assert result["scheduled_count"] == 0

    assert result["unscheduled_count"] == 3

    assert result["total_minutes"] == 0

    assert all(
        attraction["unscheduled_reason"]
        == "exceeds_daily_time_limit"
        for attraction in result["unscheduled_attractions"]
    )


def test_empty_allocation(
    controlled_optimizer,
    ranked_candidates
):

    result = controlled_optimizer.allocate_attractions(
        candidates=ranked_candidates.iloc[:0],
        latitude=26.9,
        longitude=75.8,
        days=3
    )

    assert result["candidate_count"] == 0

    assert result["scheduled_count"] == 0

    assert result["unscheduled_count"] == 0

    assert len(result["daily_allocations"]) == 3

    assert result["utilization_percentage"] == 0


def test_allocation_skips_infeasible_candidate(
    controlled_optimizer,
    ranked_candidates
):

    result = controlled_optimizer.allocate_attractions(
        candidates=ranked_candidates,
        latitude=26.9,
        longitude=75.8,
        days=1,
        daily_minutes=100,
        break_minutes=0,
        max_attractions_per_day=1,
        transport_mode="taxi"
    )

    scheduled = result["daily_allocations"][0][
        "attractions"
    ]

    assert len(scheduled) == 1

    assert scheduled[0]["place_id"] == "park_1"


def test_allocation_summary_accounting(
    controlled_optimizer,
    ranked_candidates
):

    result = controlled_optimizer.allocate_attractions(
        candidates=ranked_candidates,
        latitude=26.9,
        longitude=75.8,
        days=2
    )

    assert result["candidate_count"] == (
        result["scheduled_count"]
        + result["unscheduled_count"]
    )

    assert result["total_minutes"] == (
        result["total_visit_minutes"]
        + result["total_travel_minutes"]
        + result["total_break_minutes"]
    )

    assert result["total_minutes"] == sum(
        day["feasibility"]["total_minutes"]
        for day in result["daily_allocations"]
    )

    expected_utilization = round(
        result["total_minutes"]
        / result["total_available_minutes"]
        * 100,
        2
    )

    assert result["utilization_percentage"] == (
        expected_utilization
    )


def test_allocation_determinism_and_input_preservation(
    controlled_optimizer,
    ranked_candidates
):

    original = ranked_candidates.copy(deep=True)

    arguments = {
        "candidates": ranked_candidates,
        "latitude": 26.9,
        "longitude": 75.8,
        "days": 2
    }

    first = controlled_optimizer.allocate_attractions(
        **arguments
    )

    second = controlled_optimizer.allocate_attractions(
        **arguments
    )

    assert first == second

    pd.testing.assert_frame_equal(
        ranked_candidates,
        original
    )

@pytest.mark.parametrize(
    "invalid",
    [
        {"days": 0},
        {"days": -1},
        {"days": 2.5},
        {"days": True},
        {"max_attractions_per_day": 0},
        {"max_attractions_per_day": 1.5},
        {"max_attractions_per_day": False}
    ]
)
def test_invalid_allocation_parameters(
    controlled_optimizer,
    ranked_candidates,
    invalid
):

    arguments = {
        "candidates": ranked_candidates,
        "latitude": 26.9,
        "longitude": 75.8,
        "days": 2
    }

    arguments.update(invalid)

    with pytest.raises(ValueError):

        controlled_optimizer.allocate_attractions(
            **arguments
        )


@pytest.mark.parametrize(
    "column,value",
    [
        ("latitude", 91),
        ("longitude", 181),
        ("estimated_visit_minutes", 0),
        ("estimated_visit_minutes", 30.5),
        ("final_score", -0.1),
        ("final_score", 1.1),
        ("final_score", np.nan),
        ("place_id", "")
    ]
)
def test_invalid_allocation_candidates(
    controlled_optimizer,
    ranked_candidates,
    column,
    value
):

    invalid = ranked_candidates.copy()

    invalid[column] = invalid[column].astype(object)

    invalid.loc[invalid.index[0], column] = value

    with pytest.raises(ValueError):

        controlled_optimizer.allocate_attractions(
            candidates=invalid,
            latitude=26.9,
            longitude=75.8
        )


def test_allocation_rejects_duplicate_candidates(
    controlled_optimizer,
    ranked_candidates
):

    duplicates = pd.concat(
        [
            ranked_candidates,
            ranked_candidates.iloc[[0]]
        ],
        ignore_index=True
    )

    with pytest.raises(ValueError):

        controlled_optimizer.allocate_attractions(
            candidates=duplicates,
            latitude=26.9,
            longitude=75.8
        )


def test_allocation_rejects_mixed_destinations(
    controlled_optimizer,
    ranked_candidates
):

    invalid = ranked_candidates.copy()

    invalid.loc[
        invalid.index[0],
        "destination"
    ] = "AnotherCity"

    with pytest.raises(ValueError):

        controlled_optimizer.allocate_attractions(
            candidates=invalid,
            latitude=26.9,
            longitude=75.8
        )

@pytest.fixture
def schedule_allocation(
    controlled_optimizer,
    ranked_candidates
):

    return controlled_optimizer.allocate_attractions(
        candidates=ranked_candidates,
        latitude=26.9,
        longitude=75.8,
        days=2,
        daily_minutes=480,
        max_attractions_per_day=2,
        break_minutes=60,
        transport_mode="taxi"
    )


@pytest.fixture
def itinerary_request():

    return {
        "destination": "TestCity",
        "latitude": 26.9,
        "longitude": 75.8,
        "interests": "",
        "days": 2,
        "daily_hours": 8,
        "transport_mode": "taxi",
        "max_attractions_per_day": 2,
        "start_time": "09:00",
        "preferred_break_time": "12:30",
        "break_minutes": 60,
        "radius_km": 10,
        "ranking_method": "distance"
    }


@pytest.fixture
def generated_itinerary(
    controlled_optimizer,
    itinerary_request
):

    return controlled_optimizer.generate_itinerary(
        **itinerary_request
    )

@pytest.mark.parametrize(
    "clock,expected",
    [
        ("00:00", 0),
        ("09:00", 540),
        ("12:30", 750),
        ("17:45", 1065),
        ("23:59", 1439)
    ]
)
def test_clock_conversion(clock, expected):

    assert ItineraryOptimizer.clock_to_minutes(
        clock
    ) == expected

    assert ItineraryOptimizer.minutes_to_clock(
        expected
    ) == clock


@pytest.mark.parametrize(
    "clock",
    [
        "25:00",
        "12:60",
        "-1:30",
        "invalid",
        "",
        None,
        900
    ]
)
def test_invalid_clock_values(clock):

    with pytest.raises(ValueError):

        ItineraryOptimizer.clock_to_minutes(clock)


def test_schedule_preserves_allocation(
    controlled_optimizer,
    schedule_allocation
):

    result = controlled_optimizer.generate_schedules(
        allocation=schedule_allocation,
        latitude=26.9,
        longitude=75.8,
        start_time="09:00",
        preferred_break_time="12:30"
    )

    assert len(result["daily_schedules"]) == 2

    for key in [
        "scheduled_count",
        "total_visit_minutes",
        "total_travel_minutes",
        "total_break_minutes",
        "total_minutes"
    ]:

        assert result[key] == schedule_allocation[key]

    for allocated, scheduled in zip(
        schedule_allocation["daily_allocations"],
        result["daily_schedules"]
    ):

        expected_ids = [
            attraction["place_id"]
            for attraction in allocated["attractions"]
        ]

        actual_ids = [
            event["place_id"]
            for event in scheduled["timeline"]
            if event["event_type"] == "visit"
        ]

        assert actual_ids == expected_ids


def test_timeline_chronological_consistency(
    generated_itinerary
):

    for day in generated_itinerary["daily_schedules"]:

        previous_end = ItineraryOptimizer.clock_to_minutes(
            day["start_time"]
        )

        for event in day["timeline"]:

            start = ItineraryOptimizer.clock_to_minutes(
                event["start_time"]
            )

            end = ItineraryOptimizer.clock_to_minutes(
                event["end_time"]
            )

            assert start == previous_end

            assert end >= start

            previous_end = end

        assert previous_end == (
            ItineraryOptimizer.clock_to_minutes(
                day["end_time"]
            )
        )

        assert previous_end <= (
            ItineraryOptimizer.clock_to_minutes(
                day["latest_return_time"]
            )
        )


def test_schedule_event_duration_accounting(
    generated_itinerary
):

    for day in generated_itinerary["daily_schedules"]:

        durations = {
            "visit": 0,
            "travel": 0,
            "break": 0
        }

        for event in day["timeline"]:

            start = ItineraryOptimizer.clock_to_minutes(
                event["start_time"]
            )

            end = ItineraryOptimizer.clock_to_minutes(
                event["end_time"]
            )

            durations[event["event_type"]] += end - start

        assert durations["visit"] == day["visit_minutes"]

        assert durations["travel"] == day["travel_minutes"]

        assert durations["break"] == day["break_minutes"]

        assert sum(durations.values()) == day["total_minutes"]


def test_schedule_respects_custom_start_time(
    controlled_optimizer,
    itinerary_request
):

    result = controlled_optimizer.generate_itinerary(
        **{
            **itinerary_request,
            "start_time": "10:00"
        }
    )

    for day in result["daily_schedules"]:

        assert day["start_time"] == "10:00"

        assert day["latest_return_time"] == "18:00"

def test_daily_break_duration(generated_itinerary):

    for day in generated_itinerary["daily_schedules"]:

        breaks = [
            event
            for event in day["timeline"]
            if event["event_type"] == "break"
        ]

        assert len(breaks) == 1

        start = ItineraryOptimizer.clock_to_minutes(
            breaks[0]["start_time"]
        )

        end = ItineraryOptimizer.clock_to_minutes(
            breaks[0]["end_time"]
        )

        assert end - start == 60

        assert day["actual_break_time"] == (
            breaks[0]["start_time"]
        )


def test_zero_break_duration(
    controlled_optimizer,
    itinerary_request
):

    result = controlled_optimizer.generate_itinerary(
        **{
            **itinerary_request,
            "break_minutes": 0
        }
    )

    assert result["summary"]["total_break_minutes"] == 0

    for day in result["daily_schedules"]:

        assert not any(
            event["event_type"] == "break"
            for event in day["timeline"]
        )


def test_break_placement_nearest_completion(
    generated_itinerary
):

    preferred = ItineraryOptimizer.clock_to_minutes(
        generated_itinerary["request"][
            "preferred_break_time"
        ]
    )

    for day in generated_itinerary["daily_schedules"]:

        elapsed_break = 0
        possible_break_times = []

        for event in day["timeline"]:

            start = ItineraryOptimizer.clock_to_minutes(
                event["start_time"]
            )

            end = ItineraryOptimizer.clock_to_minutes(
                event["end_time"]
            )

            if event["event_type"] == "break":

                elapsed_break += end - start

            elif event["event_type"] == "visit":

                possible_break_times.append(
                    end - elapsed_break
                )

        actual = ItineraryOptimizer.clock_to_minutes(
            day["actual_break_time"]
        )

        minimum_deviation = min(
            abs(candidate - preferred)
            for candidate in possible_break_times
        )

        assert abs(actual - preferred) == minimum_deviation


def test_unified_itinerary_success(
    controlled_optimizer,
    generated_itinerary
):

    result = generated_itinerary

    assert result["status"] == "success"

    assert result["destination"] == "TestCity"

    assert result["coverage"]["coverage_available"] is True

    summary = result["summary"]

    assert summary["candidate_count"] == 3

    assert summary["scheduled_count"] == 3

    assert summary["unscheduled_count"] == 0

    assert summary["scheduled_days"] == 2

    assert summary["empty_days"] == 0

    assert summary["total_visit_minutes"] == 270

    assert summary["total_break_minutes"] == 120

    assert summary["total_available_minutes"] == 960

    assert controlled_optimizer.validate_itinerary(result)


def test_unified_itinerary_metadata(
    generated_itinerary
):

    methodology = generated_itinerary["methodology"]

    assert methodology["route_algorithm"] == (
        "nearest_neighbor_2opt"
    )

    assert methodology["distance_type"] == "great_circle"

    assert methodology["travel_time_status"] == (
        "heuristic_estimate"
    )

    assert methodology["optimality_guaranteed"] is False

    assert generated_itinerary["limitations"]


def test_unified_itinerary_determinism(
    controlled_optimizer,
    itinerary_request,
    generated_itinerary
):

    second = controlled_optimizer.generate_itinerary(
        **itinerary_request
    )

    assert second == generated_itinerary


def test_unified_itinerary_json_roundtrip(
    controlled_optimizer,
    generated_itinerary
):

    serialized = json.dumps(
        generated_itinerary,
        allow_nan=False,
        ensure_ascii=False
    )

    restored = json.loads(serialized)

    assert restored == generated_itinerary

    assert controlled_optimizer.validate_itinerary(
        restored
    )

@pytest.mark.parametrize(
    "overrides,expected_status,expected_count",
    [
        (
            {},
            "success",
            3
        ),
        (
            {"destination": "UnsupportedCity"},
            "unsupported_destination",
            0
        ),
        (
            {
                "interests": "zzunknowninterestzz",
                "ranking_method": "hybrid",
                "require_text_match": True
            },
            "no_matching_attractions",
            0
        ),
        (
            {
                "daily_hours": 1,
                "break_minutes": 60
            },
            "insufficient_time",
            0
        ),
        (
            {"candidate_limit": 1},
            "partial",
            1
        )
    ]
)
def test_unified_itinerary_statuses(
    controlled_optimizer,
    itinerary_request,
    overrides,
    expected_status,
    expected_count
):

    result = controlled_optimizer.generate_itinerary(
        **{
            **itinerary_request,
            **overrides
        }
    )

    assert result["status"] == expected_status

    assert result["summary"]["scheduled_count"] == (
        expected_count
    )

    assert len(result["daily_schedules"]) == 2

    assert controlled_optimizer.validate_itinerary(
        result
    )

    if expected_count == 0:

        assert result["summary"]["total_minutes"] == 0

        assert all(
            not day["timeline"]
            for day in result["daily_schedules"]
        )

@pytest.mark.parametrize(
    "overrides",
    [
        {"days": 15},
        {"daily_hours": 17},
        {"daily_hours": 0.5},
        {"daily_hours": 8.001},
        {"max_attractions_per_day": 9},
        {"radius_km": 51},
        {"candidate_limit": 0},
        {"candidate_limit": 201},
        {"candidate_limit": True},
        {"interests": "a" * 501},
        {"start_time": "20:00"},
        {"preferred_break_time": "12:99"},
        {"break_minutes": 481}
    ]
)
def test_unified_request_limits(
    controlled_optimizer,
    itinerary_request,
    overrides
):

    with pytest.raises(ValueError):

        controlled_optimizer.generate_itinerary(
            **{
                **itinerary_request,
                **overrides
            }
        )


@pytest.mark.parametrize(
    "days,attractions,expected",
    [
        (1, 2, 30),
        (3, 4, 36),
        (7, 4, 84),
        (14, 8, 200)
    ]
)
def test_dynamic_candidate_limit(
    days,
    attractions,
    expected
):

    assert ItineraryOptimizer.calculate_candidate_limit(
        days,
        attractions
    ) == expected


def test_fractional_daily_hours(
    controlled_optimizer,
    itinerary_request
):

    result = controlled_optimizer.generate_itinerary(
        **{
            **itinerary_request,
            "daily_hours": 7.5
        }
    )

    assert result["request"]["daily_minutes"] == 450

    assert result["summary"][
        "total_available_minutes"
    ] == 900


@pytest.mark.parametrize(
    "section,key,value",
    [
        ("summary", "scheduled_count", 999),
        ("summary", "total_minutes", -1),
        ("summary", "utilization_percentage", 101),
        ("summary", "total_geographic_distance_km", -1),
        ("summary", "scheduled_days", 999),
        ("coverage", "candidate_count", 999),
        ("coverage", "coverage_available", False)
    ]
)
def test_corrupted_itinerary_summary(
    controlled_optimizer,
    generated_itinerary,
    section,
    key,
    value
):

    corrupted = deepcopy(generated_itinerary)

    corrupted[section][key] = value

    with pytest.raises(ValueError):

        controlled_optimizer.validate_itinerary(
            corrupted
        )


def test_corrupted_itinerary_status(
    controlled_optimizer,
    generated_itinerary
):

    corrupted = deepcopy(generated_itinerary)

    corrupted["status"] = "invalid"

    with pytest.raises(ValueError):

        controlled_optimizer.validate_itinerary(
            corrupted
        )


def test_missing_daily_schedule(
    controlled_optimizer,
    generated_itinerary
):

    corrupted = deepcopy(generated_itinerary)

    corrupted["daily_schedules"].pop()

    with pytest.raises(ValueError):

        controlled_optimizer.validate_itinerary(
            corrupted
        )


def test_corrupted_timeline(
    controlled_optimizer,
    generated_itinerary
):

    corrupted = deepcopy(generated_itinerary)

    corrupted["daily_schedules"][0][
        "timeline"
    ][0]["start_time"] = "08:00"

    with pytest.raises(ValueError):

        controlled_optimizer.validate_itinerary(
            corrupted
        )


def test_duplicate_scheduled_attraction(
    controlled_optimizer,
    generated_itinerary
):

    corrupted = deepcopy(generated_itinerary)

    visits = [
        event
        for day in corrupted["daily_schedules"]
        for event in day["timeline"]
        if event["event_type"] == "visit"
    ]

    visits[1]["place_id"] = visits[0]["place_id"]

    with pytest.raises(ValueError):

        controlled_optimizer.validate_itinerary(
            corrupted
        )


def test_nonfinite_itinerary_json(
    controlled_optimizer,
    generated_itinerary
):

    corrupted = deepcopy(generated_itinerary)

    corrupted["invalid_value"] = float("nan")

    with pytest.raises(ValueError):

        controlled_optimizer.validate_itinerary(
            corrupted
        )

