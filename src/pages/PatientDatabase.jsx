import { useEffect, useMemo, useState, useCallback } from 'react'
import Sidebar from '../components/Sidebar.jsx'
import { api, getCurrentUser } from '../lib/api'

const PAGE_SIZE = 10
const BOT_USERNAME = import.meta.env.VITE_TELEGRAM_BOT_USERNAME || 'YourBotName'

function telegramLink(token) {
  return `https://t.me/${BOT_USERNAME}?start=${token}`
}

function relativeTime(iso) {
  if (!iso) return '—'
  const diff = Math.floor((Date.now() - new Date(iso).getTime()) / 1000)
  if (diff < 60)    return `${diff}s ago`
  if (diff < 3600)  return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}

function initials(name = '') {
  return name.split(' ').map(s => s[0]).join('').slice(0, 2).toUpperCase()
}

const RISK_STYLES = {
  high:    { bar: 'bg-risk-high',   pill: 'bg-risk-high-soft text-risk-high',     dot: 'bg-risk-high',   label: 'High Risk' },
  medium:  { bar: 'bg-risk-medium', pill: 'bg-risk-medium-soft text-risk-medium', dot: 'bg-risk-medium', label: 'Monitoring' },
  low:     { bar: 'bg-risk-low',    pill: 'bg-risk-low-soft text-risk-low',       dot: 'bg-risk-low',    label: 'Stable' },
  unknown: { bar: 'bg-slate-300',   pill: 'bg-slate-100 text-slate-500',          dot: 'bg-slate-400',   label: 'Pending' },
}


// ─────────────────────────────────────────
// Add Patient Modal
// ─────────────────────────────────────────

function AddPatientModal({ onClose, onCreated }) {
  const [form, setForm] = useState({
    full_name: '', date_of_birth: '', phone: '',
    medical_record_number: '', diagnosis: '', clinical_notes: '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const set = (field) => (e) => setForm(f => ({ ...f, [field]: e.target.value }))

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const payload = {
        full_name: form.full_name,
        ...(form.date_of_birth         && { date_of_birth: form.date_of_birth }),
        ...(form.phone                 && { phone: form.phone }),
        ...(form.medical_record_number && { medical_record_number: form.medical_record_number }),
        ...(form.diagnosis             && { diagnosis: form.diagnosis }),
        ...(form.clinical_notes        && { clinical_notes: form.clinical_notes }),
      }
      const patient = await api.createPatient(payload)
      onCreated(patient)
    } catch (err) {
      setError(err.message || 'Failed to create patient')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <>
      <div className="fixed inset-0 bg-black/40 z-50" onClick={onClose} />
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto">
          <div className="px-6 py-5 border-b border-slate-100 flex justify-between items-center">
            <div>
              <h2 className="font-semibold text-lg text-[#1F4D3F]">Register New Patient</h2>
              <p className="text-sm text-slate-500">An onboarding link will be generated for Telegram</p>
            </div>
            <button onClick={onClose} className="p-2 text-slate-400 hover:text-slate-600 rounded-full">
              <span className="material-symbols-outlined">close</span>
            </button>
          </div>

          <form onSubmit={handleSubmit} className="p-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Full Name *</label>
              <input required value={form.full_name} onChange={set('full_name')} placeholder="Jane Smith"
                className="w-full h-10 px-3 rounded-lg border border-slate-200 focus:border-[#1F4D3F] focus:ring-1 focus:ring-[#1F4D3F] outline-none text-sm" />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Medical Record #</label>
                <input value={form.medical_record_number} onChange={set('medical_record_number')} placeholder="MRN-001234"
                  className="w-full h-10 px-3 rounded-lg border border-slate-200 focus:border-[#1F4D3F] focus:ring-1 focus:ring-[#1F4D3F] outline-none text-sm" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Date of Birth</label>
                <input type="date" value={form.date_of_birth} onChange={set('date_of_birth')}
                  className="w-full h-10 px-3 rounded-lg border border-slate-200 focus:border-[#1F4D3F] focus:ring-1 focus:ring-[#1F4D3F] outline-none text-sm" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Phone</label>
              <input value={form.phone} onChange={set('phone')} placeholder="+61 400 000 000"
                className="w-full h-10 px-3 rounded-lg border border-slate-200 focus:border-[#1F4D3F] focus:ring-1 focus:ring-[#1F4D3F] outline-none text-sm" />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Diagnosis</label>
              <input value={form.diagnosis} onChange={set('diagnosis')} placeholder="e.g. Post-op cardiac surgery, Day 3"
                className="w-full h-10 px-3 rounded-lg border border-slate-200 focus:border-[#1F4D3F] focus:ring-1 focus:ring-[#1F4D3F] outline-none text-sm" />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">Clinical Notes</label>
              <textarea value={form.clinical_notes} onChange={set('clinical_notes')}
                placeholder="Follow-up instructions, allergies, medications..." rows={3}
                className="w-full px-3 py-2 rounded-lg border border-slate-200 focus:border-[#1F4D3F] focus:ring-1 focus:ring-[#1F4D3F] outline-none text-sm resize-none" />
            </div>

            {error && <div className="text-sm text-red-700 bg-red-50 px-3 py-2 rounded-lg">{error}</div>}

            <div className="flex gap-3 pt-2">
              <button type="button" onClick={onClose}
                className="flex-1 h-10 rounded-lg border border-slate-200 text-slate-600 text-sm font-medium hover:bg-slate-50 transition-colors">
                Cancel
              </button>
              <button type="submit" disabled={submitting}
                className="flex-1 h-10 rounded-lg bg-[#1F4D3F] text-white text-sm font-semibold hover:bg-[#1a3d31] transition-colors disabled:opacity-60">
                {submitting ? 'Registering…' : 'Register Patient'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </>
  )
}


// ─────────────────────────────────────────
// Patient Detail Drawer
// ─────────────────────────────────────────

function PatientDetailDrawer({ patient, onClose, onTokenRegenerated }) {
  const [regenerating, setRegenerating] = useState(false)
  const [currentPatient, setCurrentPatient] = useState(patient)

  const handleRegenerate = async () => {
    setRegenerating(true)
    try {
      const updated = await api.regenerateOnboardingToken(patient.id)
      setCurrentPatient(updated)
      onTokenRegenerated?.(updated)
    } catch (e) { console.error(e) }
    finally { setRegenerating(false) }
  }

  const link = currentPatient.onboarding_token ? telegramLink(currentPatient.onboarding_token) : null

  return (
    <>
      <div className="fixed inset-0 bg-black/30 z-50" onClick={onClose} />
      <aside className="fixed top-0 right-0 bottom-0 w-full max-w-[440px] bg-white z-50 shadow-2xl flex flex-col">
        <div className="px-6 py-5 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-lg text-[#1F4D3F]">{currentPatient.full_name}</h3>
            <p className="text-sm text-slate-500">{currentPatient.medical_record_number || 'No MRN'}</p>
          </div>
          <button onClick={onClose} className="p-2 text-slate-400 hover:text-slate-600">
            <span className="material-symbols-outlined">close</span>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {/* Clinical info */}
          <section>
            <h4 className="text-xs font-bold text-slate-400 uppercase mb-3">Clinical Information</h4>
            <div className="space-y-2">
              {currentPatient.date_of_birth && (
                <div className="flex justify-between text-sm">
                  <span className="text-slate-500">Date of Birth</span>
                  <span className="font-medium">{currentPatient.date_of_birth}</span>
                </div>
              )}
              {currentPatient.phone && (
                <div className="flex justify-between text-sm">
                  <span className="text-slate-500">Phone</span>
                  <span className="font-medium">{currentPatient.phone}</span>
                </div>
              )}
              {currentPatient.diagnosis && (
                <div className="text-sm">
                  <p className="text-slate-500 mb-1">Diagnosis</p>
                  <p className="font-medium bg-slate-50 px-3 py-2 rounded-lg">{currentPatient.diagnosis}</p>
                </div>
              )}
              {currentPatient.clinical_notes && (
                <div className="text-sm">
                  <p className="text-slate-500 mb-1">Clinical Notes</p>
                  <p className="bg-slate-50 px-3 py-2 rounded-lg text-slate-700">{currentPatient.clinical_notes}</p>
                </div>
              )}
            </div>
          </section>

          {/* Telegram onboarding */}
          <section>
            <h4 className="text-xs font-bold text-slate-400 uppercase mb-3">Telegram Onboarding</h4>

            {currentPatient.telegram_linked ? (
              <div className="flex items-center gap-3 p-3 bg-green-50 rounded-xl border border-green-100">
                <span className="material-symbols-outlined text-green-600">check_circle</span>
                <div>
                  <p className="text-sm font-semibold text-green-800">Telegram Connected</p>
                  <p className="text-xs text-green-600">
                    {currentPatient.telegram_username ? `@${currentPatient.telegram_username} · ` : ''}
                    chat_id {currentPatient.telegram_chat_id}
                  </p>
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="p-4 bg-amber-50 rounded-xl border border-amber-100">
                  <p className="text-sm font-semibold text-amber-800 mb-1">Not yet connected</p>
                  <p className="text-xs text-amber-700">
                    Share the link below with the patient. They open it on their phone to link their Telegram account.
                  </p>
                </div>

                {link ? (
                  <div>
                    <p className="text-xs font-semibold text-slate-400 uppercase mb-2">Onboarding Link</p>
                    <div className="flex items-center gap-2">
                      <code className="flex-1 text-xs bg-slate-100 px-3 py-2 rounded-lg break-all text-slate-700">
                        {link}
                      </code>
                      <button
                        onClick={() => navigator.clipboard.writeText(link)}
                        className="p-2 text-slate-400 hover:text-[#1F4D3F] rounded-lg"
                        title="Copy link"
                      >
                        <span className="material-symbols-outlined text-sm">content_copy</span>
                      </button>
                    </div>
                    <p className="text-xs text-slate-400 mt-2">Token expires 72 hours after generation.</p>
                  </div>
                ) : (
                  <p className="text-sm text-slate-500">No active token. Generate one below.</p>
                )}

                <button
                  onClick={handleRegenerate}
                  disabled={regenerating}
                  className="w-full h-9 rounded-lg border border-[#1F4D3F] text-[#1F4D3F] text-sm font-medium hover:bg-[#1F4D3F]/5 transition-colors disabled:opacity-60"
                >
                  {regenerating ? 'Generating…' : link ? 'Regenerate Token' : 'Generate Token'}
                </button>
              </div>
            )}
          </section>
        </div>
      </aside>
    </>
  )
}


// ─────────────────────────────────────────
// Main component
// ─────────────────────────────────────────

function PatientDatabase() {
  const user = useMemo(() => getCurrentUser(), [])
  const [patients,        setPatients]        = useState([])
  const [summary,         setSummary]         = useState(null)
  const [loading,         setLoading]         = useState(true)
  const [page,            setPage]            = useState(1)
  const [total,           setTotal]           = useState(0)
  const [search,          setSearch]          = useState('')
  const [searchInput,     setSearchInput]     = useState('')
  const [showAddModal,    setShowAddModal]    = useState(false)
  const [selectedPatient, setSelectedPatient] = useState(null)

  const fetchData = useCallback(async () => {
    setLoading(true)
    const params = { limit: PAGE_SIZE, page, ...(search ? { q: search } : {}) }
    try {
      const [pData, sData] = await Promise.all([api.listPatients(params), api.patientSummary()])
      const items = Array.isArray(pData) ? pData : (pData?.items ?? [])
      setPatients(items)
      setTotal(pData?.total ?? items.length)
      setSummary(sData)
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }, [page, search])

  useEffect(() => { fetchData() }, [fetchData])

  useEffect(() => {
    const t = setTimeout(() => { setSearch(searchInput); setPage(1) }, 400)
    return () => clearTimeout(t)
  }, [searchInput])

  const totalPages  = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const firstOnPage = total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1
  const lastOnPage  = Math.min(page * PAGE_SIZE, total)

  const pageWindow = useMemo(() => {
    const pages = new Set([1, totalPages])
    for (let p = Math.max(1, page - 1); p <= Math.min(totalPages, page + 1); p++) pages.add(p)
    return [...pages].sort((a, b) => a - b)
  }, [page, totalPages])

  const handlePatientCreated = async (newPatient) => {
    setShowAddModal(false)
    setSelectedPatient(newPatient)
    fetchData()
  }

  const summaryStats = [
    { label: 'Total Patients', value: summary?.total       ?? total, color: 'text-[#1F4D3F]' },
    { label: 'High Risk',      value: summary?.high_risk   ?? '—',   color: 'text-red-600' },
    { label: 'Monitoring',     value: summary?.medium_risk ?? '—',   color: 'text-amber-600' },
    { label: 'Avg Follow-up',  value: summary?.avg_interval ? `${summary.avg_interval}d` : '—', color: 'text-blue-600' },
  ]

  const pBase    = 'w-8 h-8 flex items-center justify-center rounded border text-xs transition-all'
  const pActive  = pBase + ' border-[#1F4D3F] bg-[#1F4D3F] text-white font-bold'
  const pInact   = pBase + ' border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
  const pDisable = pBase + ' border-slate-100 bg-white text-slate-300 cursor-not-allowed'

  return (
    <div className="bg-bg-canvas font-body text-on-background flex h-screen overflow-hidden">
      <Sidebar
        userName={user?.full_name || 'Doctor'}
        userRole={user?.roles?.includes('clinic_admin') ? 'Clinic Admin' : 'Lead Clinician'}
        role="doctor"
      />

      <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header className="flex justify-between items-center px-8 w-full h-16 sticky top-0 z-40 bg-[#FAF9F6]/80 backdrop-blur-md border-b border-slate-200">
          <div className="flex items-center gap-8 flex-1">
            <div className="relative w-full max-w-md">
              <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">search</span>
              <input type="text" value={searchInput} onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search patients by name..."
                className="w-full bg-surface-container-low rounded-input pl-10 pr-4 py-2 border-transparent focus:border-primary focus:ring-1 focus:ring-primary text-body-sm outline-none transition-all" />
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={() => setShowAddModal(true)}
              className="flex items-center gap-2 h-9 px-4 rounded-lg bg-[#1F4D3F] text-white text-sm font-semibold hover:bg-[#1a3d31] transition-colors">
              <span className="material-symbols-outlined text-sm">person_add</span>
              Add Patient
            </button>
          </div>
        </header>

        <div className="flex-1 overflow-y-auto p-8 max-w-[1440px] mx-auto w-full">
          <div className="flex items-baseline justify-between mb-8">
            <div>
              <h1 className="font-h1 text-h1 text-ink-primary">Patient Database</h1>
              <p className="font-body text-ink-muted mt-1">{total.toLocaleString()} registered patients</p>
            </div>
          </div>

          {/* KPI cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            {summaryStats.map((s, i) => (
              <div key={i} className="rounded-xl bg-white border border-slate-100 p-5 shadow-sm">
                <p className="text-xs font-semibold text-slate-400 uppercase mb-2">{s.label}</p>
                <p className={`text-3xl font-bold ${s.color}`}>{s.value}</p>
              </div>
            ))}
          </div>

          {/* Table */}
          <div className="bg-white border border-slate-100 rounded-xl overflow-hidden shadow-sm">
            <div className="grid grid-cols-12 gap-4 px-6 py-4 bg-slate-50 border-b border-slate-100">
              <div className="col-span-4 text-xs font-bold text-slate-400 uppercase">Patient</div>
              <div className="col-span-2 text-xs font-bold text-slate-400 uppercase text-center">Risk</div>
              <div className="col-span-2 text-xs font-bold text-slate-400 uppercase">Telegram</div>
              <div className="col-span-2 text-xs font-bold text-slate-400 uppercase">Diagnosis</div>
              <div className="col-span-1 text-xs font-bold text-slate-400 uppercase">Last Contact</div>
              <div className="col-span-1 text-xs font-bold text-slate-400 uppercase text-right">Action</div>
            </div>

            <div className="divide-y divide-slate-50">
              {loading ? (
                <p className="text-center text-slate-400 py-12">Loading…</p>
              ) : patients.length === 0 ? (
                <div className="text-center py-16">
                  <span className="material-symbols-outlined text-4xl text-slate-300">group</span>
                  <p className="text-slate-400 mt-2">No patients registered yet.</p>
                  <button onClick={() => setShowAddModal(true)}
                    className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#1F4D3F] text-white text-sm font-semibold">
                    <span className="material-symbols-outlined text-sm">person_add</span>
                    Register First Patient
                  </button>
                </div>
              ) : patients.map((p) => {
                const risk  = p.current_risk ?? 'unknown'
                const style = RISK_STYLES[risk] ?? RISK_STYLES.unknown
                return (
                  <div key={p.patient_id}
                    onClick={() => api.getPatient(p.patient_id).then(setSelectedPatient).catch(console.error)}
                    className="grid grid-cols-12 gap-4 px-6 py-4 items-center hover:bg-slate-50/50 cursor-pointer relative transition-colors">
                    <div className={`absolute left-0 top-3 bottom-3 w-1 rounded-r-full ${style.bar}`} />

                    <div className="col-span-4 flex items-center gap-3">
                      <div className="w-9 h-9 rounded-full bg-slate-100 flex items-center justify-center shrink-0">
                        <span className="text-xs font-bold text-slate-400">{initials(p.full_name)}</span>
                      </div>
                      <div>
                        <p className="font-semibold text-sm text-slate-800">{p.full_name}</p>
                        <p className="text-xs text-slate-400 font-mono">{p.patient_id?.toString().slice(0, 8)}…</p>
                      </div>
                    </div>

                    <div className="col-span-2 flex justify-center">
                      <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold ${style.pill}`}>
                        <span className={`w-1.5 h-1.5 rounded-full ${style.dot}`} />
                        {style.label}
                      </span>
                    </div>

                    <div className="col-span-2">
                      {p.telegram_linked ? (
                        <span className="inline-flex items-center gap-1 text-xs text-green-700 font-medium">
                          <span className="material-symbols-outlined text-sm">check_circle</span> Connected
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs text-amber-600">
                          <span className="material-symbols-outlined text-sm">qr_code</span> Pending Link
                        </span>
                      )}
                    </div>

                    <div className="col-span-2">
                      <p className="text-sm text-slate-600 truncate">{p.diagnosis || '—'}</p>
                    </div>

                    <div className="col-span-1">
                      <p className="text-sm text-slate-500">{relativeTime(p.last_contact_at)}</p>
                    </div>

                    <div className="col-span-1 text-right">
                      <button className="p-1.5 text-slate-300 hover:text-[#1F4D3F] rounded-lg">
                        <span className="material-symbols-outlined text-sm">chevron_right</span>
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>

            {total > PAGE_SIZE && (
              <div className="px-6 py-4 bg-slate-50 flex justify-between items-center border-t border-slate-100">
                <p className="text-xs text-slate-400">Showing {firstOnPage}–{lastOnPage} of {total.toLocaleString()}</p>
                <div className="flex items-center gap-2">
                  <button disabled={page <= 1} onClick={() => setPage(p => p - 1)} className={page <= 1 ? pDisable : pInact}>
                    <span className="material-symbols-outlined text-sm">chevron_left</span>
                  </button>
                  {pageWindow.map((p, i, arr) => (
                    <span key={p}>
                      {i > 0 && arr[i - 1] !== p - 1 && <span className="text-slate-300 px-1">…</span>}
                      <button onClick={() => setPage(p)} className={p === page ? pActive : pInact}>{p}</button>
                    </span>
                  ))}
                  <button disabled={page >= totalPages} onClick={() => setPage(p => p + 1)} className={page >= totalPages ? pDisable : pInact}>
                    <span className="material-symbols-outlined text-sm">chevron_right</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>

      {showAddModal && (
        <AddPatientModal onClose={() => setShowAddModal(false)} onCreated={handlePatientCreated} />
      )}

      {selectedPatient && (
        <PatientDetailDrawer
          patient={selectedPatient}
          onClose={() => setSelectedPatient(null)}
          onTokenRegenerated={(updated) => setSelectedPatient(updated)}
        />
      )}
    </div>
  )
}

export default PatientDatabase
