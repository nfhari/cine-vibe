import { createContext, useContext, useEffect, useState } from 'react'
import { api } from './api'

const CityContext = createContext({ city: '', cities: [], setCity: () => {} })
const KEY = 'cv_city'

export function CityProvider({ children }) {
  const [city, setCityState] = useState(() => localStorage.getItem(KEY) ?? 'Hyderabad')
  const [cities, setCities] = useState([])

  useEffect(() => {
    api.cities().then(setCities).catch(() => setCities([]))
  }, [])

  const setCity = (c) => {
    localStorage.setItem(KEY, c)
    setCityState(c)
  }
  return <CityContext.Provider value={{ city, cities, setCity }}>{children}</CityContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export const useCity = () => useContext(CityContext)
