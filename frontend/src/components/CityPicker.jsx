import { MapPin } from 'lucide-react'
import { useCity } from '../lib/city'

export default function CityPicker() {
  const { city, cities, setCity } = useCity()
  return (
    <label className="city-picker" title="Choose your city">
      <MapPin size={16} />
      <select value={city} onChange={(e) => setCity(e.target.value)} aria-label="City">
        {cities.map((c) => (
          <option key={c} value={c}>
            {c}
          </option>
        ))}
        <option value="">All cities</option>
      </select>
    </label>
  )
}
