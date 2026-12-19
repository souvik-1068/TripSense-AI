
import {
  useEffect,
  useRef,
  useState,
} from 'react'

import { Compass } from 'lucide-react'

import { travelApi } from '../api/travelApi'
import { formatCurrency } from '../utils/formatters'

import PageHeader from '../components/PageHeader'
import TripPlannerForm from '../components/TripPlannerForm'
import DestinationCard from '../components/DestinationCard'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

function TripPlanner() {
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const controllerRef = useRef(null)
  const lastRequestRef = useRef(null)

  useEffect(() => {
    return () => {
      controllerRef.current?.abort()
    }
  }, [])

  async function handlePlanTrip(payload) {
    controllerRef.current?.abort()

    const controller = new AbortController()

    controllerRef.current = controller
    lastRequestRef.current = payload

    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const response = await travelApi.planTrip(
        payload,
        {
          signal: controller.signal,
        }
      )

      if (!controller.signal.aborted) {
        setResult(response)
      }

    } catch (requestError) {
      if (!controller.signal.aborted) {
        setError(
          requestError.message ||
          'Unable to plan your trip.'
        )
      }

    } finally {
      if (!controller.signal.aborted) {
        setLoading(false)
      }
    }
  }

  function handleRetry() {
    if (lastRequestRef.current) {
      handlePlanTrip(lastRequestRef.current)
    }
  }

  const recommendations =
    result?.recommendations || []

  const affordableCount = recommendations.filter(
    (item) => item.within_budget
  ).length

  return (
    <div>
      <PageHeader
        title="Plan a Trip"
        description="Discover destinations based on your interests, travel preferences and total budget."
      />

      <TripPlannerForm
        onSubmit={handlePlanTrip}
        loading={loading}
      />

      <section
        aria-label="Trip recommendations"
        aria-busy={loading}
        className="mt-8"
      >
        {loading ? (
          <LoadingSpinner message="Finding destinations that match your preferences..." />

        ) : error ? (
          <ErrorMessage
            title="Unable to generate recommendations"
            message={error}
            onRetry={handleRetry}
          />

        ) : result ? (
          <>
            <div className="mb-5">
              <h2 className="text-xl font-bold text-slate-900">
                Recommended destinations
              </h2>

              <p className="mt-2 text-sm text-slate-500">
                {recommendations.length} recommendations
                {' · '}
                {affordableCount} within budget
                {' · '}
                {result.days} days
                {' · '}
                {result.travelers} travelers
                {' · '}
                {formatCurrency(result.total_budget)} budget
              </p>
            </div>

            {recommendations.length === 0 ? (
              <EmptyState
                title="No matching destinations"
                description={
                  result.affordable_only
                    ? 'Try increasing your budget, reducing trip duration, changing interests, or allowing destinations above your budget.'
                    : 'Try changing your travel interests or trip preferences.'
                }
              />

            ) : (
              <div className="space-y-5">
                {recommendations.map((recommendation, index) => (
                  <DestinationCard
                    key={recommendation.destination}
                    recommendation={recommendation}
                    rank={index + 1}
                    totalBudget={result.total_budget}
                  />
                ))}
              </div>
            )}
          </>

        ) : (
          <EmptyState
            icon={Compass}
            title="Your next adventure starts here"
            description="Enter your travel preferences above to receive personalized destination recommendations and estimated travel costs."
          />
        )}
      </section>
    </div>
  )
}

export default TripPlanner
