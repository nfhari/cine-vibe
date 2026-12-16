const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

/** Guest identity kept in localStorage; the API uses it for seat holds, bookings and ratings. */
export function getUserId() {
  let id = localStorage.getItem('cv_user_id')
  if (!id) {
    id = 'u-' + (crypto.randomUUID?.() ?? Math.random().toString(36).slice(2) + Date.now().toString(36)).replace(/[^A-Za-z0-9-]/g, '')
    localStorage.setItem('cv_user_id', id)
  }
  return id
}

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : detail?.message || 'Request failed')
    this.status = status
    this.detail = detail
  }
}

const API_LABEL = BASE || 'the API (http://localhost:8070 in local dev)'
const UNREACHABLE = `Can't reach ${API_LABEL}. Make sure the backend is running, then try again.`

const TIMEOUT_MS = 15000

async function request(path, { method = 'GET', body, signal } = {}) {
  let res
  const timeout = AbortSignal.timeout(TIMEOUT_MS)
  try {
    res = await fetch(`${BASE}/api${path}`, {
      method,
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
      headers: { 'Content-Type': 'application/json', 'X-User-Id': getUserId() },
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch (e) {
    if (e.name === 'AbortError' && signal?.aborted) throw e
    if (e.name === 'TimeoutError' || timeout.aborted) {
      throw new ApiError(0, `${API_LABEL} didn't answer in ${TIMEOUT_MS / 1000}s. Is the backend (and its database) running?`)
    }
    throw new ApiError(0, UNREACHABLE)
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  // The Vite dev proxy answers 5xx with no JSON body when the API is down.
  if (!res.ok && data === null && res.status >= 500) throw new ApiError(res.status, UNREACHABLE)
  if (!res.ok) {
    let detail = data?.detail ?? res.statusText
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg).join(', ')
    throw new ApiError(res.status, detail)
  }
  return data
}

export const api = {
  titles: (params = {}, signal) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString()
    return request(`/titles${qs ? `?${qs}` : ''}`, { signal })
  },
  title: (id) => request(`/titles/${id}`),
  titleShows: (id, city) => request(`/titles/${id}/shows${city ? `?city=${encodeURIComponent(city)}` : ''}`),
  cities: () => request('/cities'),
  languages: () => request('/languages'),
  rate: (id, stars) => request(`/titles/${id}/ratings`, { method: 'POST', body: { stars } }),
  show: (id) => request(`/shows/${id}`),
  seats: (id) => request(`/shows/${id}/seats`),
  hold: (id, seats) => request(`/shows/${id}/hold`, { method: 'POST', body: { seats } }),
  release: (id) => request(`/shows/${id}/hold`, { method: 'DELETE' }),
  book: (body) => request('/bookings', { method: 'POST', body }),
  booking: (code) => request(`/bookings/${code}`),
  myBookings: () => request('/bookings'),
}
