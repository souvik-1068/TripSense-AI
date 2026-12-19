
export const travelInterests = [
  'Beaches',
  'Mountains',
  'Adventure',
  'Nature',
  'Culture',
  'History',
  'Nightlife',
  'Food',
  'Relaxation',
  'Trekking',
  'Wildlife',
  'Photography',
]

export const travelStyles = [
  { value: 'budget', label: 'Budget' },
  { value: 'standard', label: 'Standard' },
  { value: 'premium', label: 'Premium' },
]

export const transportModes = [
  { value: 'public', label: 'Public transport' },
  { value: 'scooty', label: 'Scooty / Motorcycle' },
  { value: 'taxi', label: 'Taxi' },
]

export const defaultTripPreferences = {
  interests: '',
  total_budget: 20000,
  days: 4,
  travelers: 2,
  travel_style: 'budget',
  transport_mode: 'public',
  nightlife_outings: 0,
  intercity_cost: 0,
  buffer_percent: 10,
  top_n: 5,
  affordable_only: true,
}
