/**
 * FollowClaw API client.
 *
 * All backend calls go through here. Services:
 *   - Backend (FastAPI):          API_BASE  — http://localhost:8000
 *   - Chatbot / Messaging:        called by backend internally, never by frontend
 *
 * The frontend only ever talks to the backend. The backend routes to
 * chatbot and messaging microservices. This is the correct architecture
 * for an on-premise hospital product.
 */

const API_BASE   = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const WS_BASE    = import.meta.env.VITE_WS_BASE_URL  || 'ws://localhost:8000'
const TOKEN_KEY  = 'followclaw.access_token'
const REFRESH_KEY = 'followclaw.refresh_token'
const USER_KEY   = 'followclaw.user'

// ─────────────────────────────────────────
// Session storage
// ─────────────────────────────────────────

export function getToken()  { return localStorage.getItem(TOKEN_KEY) || '' }

export function setSession({ access_token, refresh_token, user }) {
  if (access_token)  localStorage.setItem(TOKEN_KEY,   access_token)
  if (refresh_token) localStorage.setItem(REFRESH_KEY, refresh_token)
  if (user)          localStorage.setItem(USER_KEY,    JSON.stringify(user))
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_KEY)
  localStorage.removeItem(USER_KEY)
}

export function getCurrentUser() {
  try { return JSON.parse(localStorage.getItem(USER_KEY)) } catch { return null }
}

// ─────────────────────────────────────────
// HTTP wrapper
// ─────────────────────────────────────────

async function request(path, { method = 'GET', body, signal } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal,
  })

  if (res.status === 401) {
    clearSession()
    if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
      window.location.href = '/login'
    }
    const err = new Error('Unauthorized'); err.status = 401; throw err
  }

  let data = null
  const text = await res.text()
  if (text) { try { data = JSON.parse(text) } catch { data = text } }

  if (!res.ok) {
    const err = new Error((data && (data.detail || data.message)) || `HTTP ${res.status}`)
    err.status = res.status; err.detail = data; throw err
  }

  return data
}

// ─────────────────────────────────────────
// Auth
// ─────────────────────────────────────────

export async function login(email, password) {
  const data = await request('/auth/login', { method: 'POST', body: { email, password } })
  setSession({ access_token: data.tokens?.access_token, refresh_token: data.tokens?.refresh_token, user: data.user })
  return data
}

export async function register(fullName, email, password, inviteCode) {
  return request('/auth/register', { method: 'POST', body: { full_name: fullName, email, password, invite_code: inviteCode } })
}

export async function requestPasswordReset(email) {
  return request('/auth/forgot-password', { method: 'POST', body: { email } })
}

export function logout() { clearSession(); window.location.href = '/login' }

// ─────────────────────────────────────────
// API object — all authenticated endpoints
// ─────────────────────────────────────────

export const api = {
  // ── Conversations ──
  listConversations: (params = {}) => request(`/conversations${_qs(params)}`),
  getConversation:   (id)          => request(`/conversations/${id}`),
  acknowledge:       (id)          => request(`/conversations/${id}/ack`, { method: 'POST' }),
  summary:           ()            => request('/conversations/summary'),
  simulate:          (payload)     => request('/conversations/simulate', { method: 'POST', body: payload }),

  // ── Patients ──
  listPatients:   (params = {}) => request(`/patients${_qs(params)}`),
  patientSummary: ()            => request('/patients/summary'),
  getPatient:     (id)          => request(`/patients/${id}`),

  /**
   * Create a new patient (admin or doctor).
   * @param {Object} payload - { full_name, date_of_birth?, phone?, medical_record_number?,
   *                             assigned_doctor_id?, diagnosis?, clinical_notes? }
   */
  createPatient: (payload) => request('/patients', { method: 'POST', body: payload }),

  /**
   * Regenerate the QR onboarding token for a patient.
   * Returns a new PatientDetail with a fresh onboarding_token.
   */
  regenerateOnboardingToken: (id) => request(`/patients/${id}/regenerate-token`, { method: 'POST' }),

  // ── Invitations ──
  listInvitations:  (params = {}) => request(`/invitations${_qs(params)}`),
  createInvitation: (payload)     => request('/invitations', { method: 'POST', body: payload }),

  // ── Admin ──
  adminSummary: ()            => request('/admin/summary'),
  listDoctors:  (params = {}) => request(`/admin/doctors${_qs(params)}`),
}

// ─────────────────────────────────────────
// WebSocket — real-time alerts
// ─────────────────────────────────────────

export function openDoctorSocket({ onAlert, onMessage, onStatus } = {}) {
  let ws = null
  let closedByUser = false
  let reconnectTimer = null

  const connect = () => {
    onStatus?.('connecting')
    ws = new WebSocket(`${WS_BASE}/ws/doctor`)
    ws.onopen    = () => onStatus?.('open')
    ws.onmessage = (ev) => {
      let payload = null
      try { payload = JSON.parse(ev.data) } catch { return }
      if (!payload?.type) return
      if (payload.type === 'high_risk_alert') onAlert?.(payload)
      else if (payload.type === 'new_message') onMessage?.(payload)
    }
    ws.onclose = () => {
      onStatus?.('closed')
      if (closedByUser) return
      reconnectTimer = setTimeout(connect, 2000)
    }
  }

  connect()
  return () => {
    closedByUser = true
    if (reconnectTimer) clearTimeout(reconnectTimer)
    try { ws?.close() } catch { /* noop */ }
  }
}

// ─────────────────────────────────────────
// Internal
// ─────────────────────────────────────────

function _qs(params = {}) {
  const qs = new URLSearchParams(params).toString()
  return qs ? `?${qs}` : ''
}
