
# Travel Budget Estimation Engine

## 1. Objective

The TripSense AI budget estimation engine generates
personalized travel expense estimates based on
destination, trip duration, group size, travel style,
transportation preferences and available budget.

## 2. Architecture

The system consists of three components:

- DestinationRecommender: Content-based and hybrid
  destination recommendation engine.
- BudgetEstimator: Rule-based travel expense estimation.
- TripPlanner: Integrated recommendation and budget
  filtering service.

## 3. Dataset

Detailed cost profiles are available for:

- Goa
- Puri
- Jaipur
- Manali
- Darjeeling

Data source: data/raw/travel_costs.csv

The dataset contains accommodation, food,
transportation, fuel, activities and nightlife rates.

All current cost profiles are illustrative development
data and do not represent verified market prices.

## 4. Estimation Methodology

### Accommodation

Rooms = ceil(travelers / 2)

Nights = days - 1

Accommodation cost = rooms * nights * hotel rate

Single-day trips require no accommodation by default.

### Food

Food cost = travelers * days * daily food rate

### Transportation

Supported transportation modes:

- Scooty rental
- Public transportation
- Taxi

Vehicle requirements are calculated according to
assumed passenger capacity.

### Travel Styles

Hotel and food cost multipliers:

- Budget: 1.0
- Standard: 1.7
- Premium: 3.0

### Total Trip Cost

Subtotal includes accommodation, food,
local transportation, activities, nightlife
and intercity transportation.

Total cost = subtotal + contingency buffer

The default contingency buffer is 10%.

## 5. Recommendation Integration

The TripPlanner retrieves relevant destination
candidates before applying personalized budget
constraints.

Destinations with detailed cost profiles use
the BudgetEstimator service.

Other destinations use a basic catalog estimate:

Basic cost = daily budget * days * travelers

Intercity transportation and contingency costs
are subsequently added.

Basic estimates do not model travel style,
transportation preferences, nightlife or
group-sharing benefits.

## 6. Sample Calculation

Destination: Goa

Duration: 4 days
Travelers: 2
Travel style: Budget
Transportation: Scooty
Nightlife outings: 1
Intercity cost: INR 0

| Expense | Estimated Cost (INR) |
|---|---:|
| Accommodation | 3600 |
| Food | 4000 |
| Local transportation | 2200 |
| Activities | 2400 |
| Nightlife | 1400 |
| Subtotal | 13600 |
| Contingency buffer | 1360 |
| Total cost | 14960 |
| Cost per person | 7480 |

## 7. Automated Testing

The project contains:

- 23 recommendation engine tests
- 28 budget estimator tests
- 13 integration tests

Total: 64 automated tests.

Tests cover calculation correctness, input validation,
dataset validation, affordability filtering,
fallback estimation and recommendation integration.

These tests validate software behavior rather than
real-world travel price accuracy.

## 8. Limitations

- All current cost profiles are illustrative.
- Detailed estimates cover only 5 of 20 destinations.
- Basic estimates have lower detail.
- Seasonal price fluctuations are not modeled.
- Live accommodation and rental availability
  are not verified.
- Intercity costs require user input.
- Travel style multipliers are manually configured.
- Vehicle and room-sharing assumptions may not
  match actual traveler requirements.
- The budget estimator is rule-based, not a
  trained machine learning regression model.

## 9. Future Improvements

- Collect verified travel price observations.
- Expand detailed cost profiles.
- Introduce seasonal pricing adjustments.
- Estimate price ranges and uncertainty.
- Integrate live transportation information.
- Evaluate estimates against actual trip expenses.
- Explore ML-based price prediction when
  sufficient training data becomes available.

## 10. Execution

Run the budget estimator:

    python -m services.budget_estimator

Run the integrated planner:

    python -m services.trip_planner

Run automated tests:

    python -m pytest tests/ -v
