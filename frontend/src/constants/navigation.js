
import {
  LayoutDashboard,
  Compass,
  MapPin,
  Wallet,
  Utensils,
  Bike,
  CalendarDays,
} from 'lucide-react'

export const navigation = [
  {
    label: 'Dashboard',
    path: '/',
    icon: LayoutDashboard,
    description: 'Your travel planning workspace',
  },
  {
    label: 'Plan a Trip',
    path: '/plan',
    icon: Compass,
    description: 'Find destinations based on your interests and budget',
  },
  {
    label: 'Destinations',
    path: '/destinations',
    icon: MapPin,
    description: 'Explore destinations across India',
  },
  {
    label: 'Budget',
    path: '/budget',
    icon: Wallet,
    description: 'Estimate and compare travel expenses',
  },
  {
    label: 'Food & Nightlife',
    path: '/places',
    icon: Utensils,
    description: 'Discover restaurants, cafes and nightlife',
  },
  {
    label: 'Transportation',
    path: '/transport',
    icon: Bike,
    description: 'Explore rentals and local transportation',
  },
  {
    label: 'Itinerary',
    path: '/itinerary',
    icon: CalendarDays,
    description: 'Build personalized daily travel schedules',
  },
]
