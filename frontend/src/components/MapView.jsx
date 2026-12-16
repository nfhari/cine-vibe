import { MapPin, Navigation } from 'lucide-react'
import { mapsDirections, mapsEmbed } from '../lib/format'

/** Feature 7: Google Maps view of the venue plus a one-tap navigate link. */
export default function MapView({ venue, height = 220 }) {
  return (
    <div className="map-card">
      <iframe
        title={`Map of ${venue.name}`}
        src={mapsEmbed(venue)}
        style={{ height }}
        loading="lazy"
        referrerPolicy="no-referrer-when-downgrade"
        allowFullScreen
      />
      <div className="map-meta">
        <div>
          <strong>
            <MapPin size={14} /> {venue.name}
          </strong>
          <p className="muted">{venue.address}</p>
        </div>
        <a className="btn btn-ghost small" href={mapsDirections(venue)} target="_blank" rel="noreferrer">
          <Navigation size={15} /> Navigate
        </a>
      </div>
    </div>
  )
}
