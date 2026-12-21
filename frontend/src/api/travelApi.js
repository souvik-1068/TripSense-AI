
import { apiRequest } from './client'

export const travelApi = {
  getInfo(options = {}) {
    return apiRequest('/', options)
  },

  getHealth(options = {}) {
    return apiRequest('/health', options)
  },

  getDestinations(options = {}) {
    return apiRequest('/destinations', options)
  },

  recommendDestinations(payload, options = {}) {
    return apiRequest('/recommendations', {
      ...options,
      method: 'POST',
      body: payload,
    })
  },

  estimateBudget(payload, options = {}) {
    return apiRequest('/budget/estimate', {
      ...options,
      method: 'POST',
      body: payload,
    })
  },

  planTrip(payload, options = {}) {
    return apiRequest('/trips/plan', {
      ...options,
      method: 'POST',
      body: payload,
    })
  },

  recommendPlaces(payload, options = {}) {
    return apiRequest('/places/recommend', {
      ...options,
      method: 'POST',
      body: payload,
    })
  },

  recommendTransport(payload, options = {}) {
    return apiRequest('/transport/recommend', {
      timeout: 180000,
      ...options,
      method: 'POST',
      body: payload,
    })
  },

  compareTransport(payload, options = {}) {
    return apiRequest('/transport/compare', {
      ...options,
      method: 'POST',
      body: payload,
    })
  },

  generateItinerary(payload, options = {}) {
    return apiRequest('/itinerary/generate', {
      ...options,
      method: 'POST',
      body: payload,
    })
  },
}
