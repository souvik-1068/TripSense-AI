
import { useEffect } from 'react'

import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  Polyline,
  useMap,
} from 'react-leaflet'

import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

import { formatDuration } from '../utils/formatters'

function createMarkerIcon(label, isBase = false) {
  return L.divIcon({
    className: '',
    html: `
      <div style="
        width: 32px;
        height: 32px;
        display: flex;
        align-items: center;
        justify-content: center;
        border: 2px solid white;
        border-radius: 50%;
        background: ${isBase ? '#334155' : '#0f766e'};
        color: white;
        font-weight: bold;
        box-shadow: 0 2px 6px rgba(0,0,0,0.3);
      ">${label}</div>
    `,
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    popupAnchor: [0, -16],
  })
}

function FitMapBounds({ positions }) {
  const map = useMap()

  useEffect(() => {
    if (positions.length === 1) {
      map.setView(positions[0], 13)
    } else if (positions.length > 1) {
      map.fitBounds(positions, {
        padding: [35, 35],
        maxZoom: 15,
      })
    }
  }, [map, positions])

  return null
}

function ItineraryMap({ day, request }) {
  if (!day || !request) return null

  const base = [request.latitude, request.longitude]

  if (!base.every(Number.isFinite)) return null

  const visits = (day.timeline || []).filter(
    (event) =>
      event.event_type === 'visit' &&
      Number.isFinite(event.latitude) &&
      Number.isFinite(event.longitude)
  )

  const positions = [
    base,
    ...visits.map((visit) => [
      visit.latitude,
      visit.longitude,
    ]),
  ]

  const routePositions =
    visits.length > 0
      ? [...positions, base]
      : []

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <h2 className="text-lg font-semibold">
        Day {day.day} attraction map
      </h2>

      <p className="mt-2 text-sm text-slate-500">
        Numbered markers represent the planned visit order.
      </p>

      <div className="relative z-0 mt-4 overflow-hidden rounded-xl">
        <MapContainer
          center={base}
          zoom={13}
          scrollWheelZoom={false}
          style={{ height: '380px', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <FitMapBounds positions={positions} />

          <Marker
            position={base}
            icon={createMarkerIcon('H', true)}
          >
            <Popup>
              Accommodation / reference location
              <br />
              Daily starting and return point
            </Popup>
          </Marker>

          {visits.map((visit, index) => (
            <Marker
              key={visit.place_id ?? index}
              position={[visit.latitude, visit.longitude]}
              icon={createMarkerIcon(index + 1)}
            >
              <Popup>
                <strong>{visit.title}</strong>
                <br />
                Stop {index + 1}
                <br />
                {visit.start_time} – {visit.end_time}
                <br />
                {formatDuration(visit.duration_minutes)}
              </Popup>
            </Marker>
          ))}

          {routePositions.length > 1 && (
            <Polyline
              positions={routePositions}
              pathOptions={{
                color: '#0f766e',
                weight: 3,
                dashArray: '8 8',
              }}
            />
          )}
        </MapContainer>
      </div>

      <div className="mt-4 flex flex-wrap gap-4 text-xs text-slate-600">
        <span>H — Accommodation / reference point</span>
        <span>1, 2, 3... — Attraction visit order</span>
      </div>

      <p className="mt-3 rounded-lg bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
        Dashed lines show straight-line connections between
        scheduled attractions, not actual road routes.
        Map tiles require an internet connection.
      </p>
    </section>
  )
}

export default ItineraryMap
