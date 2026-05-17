import { useEffect, useMemo, useState } from 'react'
import Sidebar from '../components/Sidebar.jsx'
import { api, getCurrentUser } from '../lib/api'

const PAGE_SIZE = 10

const RISK_LABEL = { high: 'High Risk', medium: 'Observation', low: 'Low Risk' }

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

function PatientDatabase() {
  const user = useMemo(() => getCurrentUser(), [])
  const [patients,    setPatients]    = useState([])
  const [summary,     setSummary]     = useState(null)
  const [loading,     setLoading]     = useState(true)
  const [page,        setPage]        = useState(1)
  const [total,       setTotal]       = useState(0)
  const [search,      setSearch]      = useState('')
  const [searchInput, setSearchInput] = useState('')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    const params = { limit: PAGE_SIZE, page, ...(search ? { q: search } : {}) }
    Promise.all([
      api.listPatients(params),
      summary === null ? api.patientSummary() : Promise.resolve(null),
    ])
      .then(([pData, sData]) => {
        if (cancelled) return
        const items = Array.isArray(pData) ? pData : (pData?.items ?? [])
        setPatients(items)
        setTotal(pData?.total ?? items.length)
        if (sData) setSummary(sData)
      })
      .catch(() => {})
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [page, search]) // eslint-disable-line react-hooks/exhaustive-deps

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  // Debounce search input
  useEffect(() => {
    const t = setTimeout(() => { setSearch(searchInput); setPage(1) }, 400)
    return () => clearTimeout(t)
  }, [searchInput])

  const summaryStats = [
    { label: 'Total Population',    value: summary?.total         ?? total,    valueColor: 'text-primary',     badge: null,       badgeStyle: '' },
    { label: 'High Risk Cases',     value: summary?.high_risk     ?? '—',      valueColor: 'text-risk-high',   badge: 'ACT NOW',  badgeStyle: 'bg-risk-high-soft text-risk-high px-1.5 py-0.5 rounded text-[10px] font-bold font-mono' },
    { label: 'Observation',         value: summary?.medium_risk   ?? '—',      valueColor: 'text-risk-medium', badge: 'STABLE',   badgeStyle: 'text-ink-muted text-xs font-mono' },
    { label: 'Avg Contact Interval',value: summary?.avg_interval  ?? '—',      valueColor: 'text-info',        badge: 'verified', badgeStyle: 'icon' },
  ]

  // Risk style mappings
  const riskStyles = {
    high: { bar: 'bg-risk-high', pill: 'bg-risk-high-soft text-risk-high', dot: 'bg-risk-high' },
    medium: { bar: 'bg-risk-medium', pill: 'bg-risk-medium-soft text-risk-medium', dot: 'bg-risk-medium' },
    low: { bar: 'bg-risk-low', pill: 'bg-risk-low-soft text-risk-low', dot: 'bg-risk-low' },
  }

  // Pagination buttons
  const paginationBtnBase = 'w-8 h-8 flex items-center justify-center rounded border text-xs transition-all'
  const paginationActive = paginationBtnBase + ' border-primary bg-primary text-on-primary font-bold'
  const paginationInactive = paginationBtnBase + ' border-border-strong bg-surface text-ink-primary hover:bg-surface-container-high'
  const paginationDisabled = paginationBtnBase + ' border-border-strong bg-surface text-ink-muted opacity-30 cursor-not-allowed'

  const firstOnPage = total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1
  const lastOnPage  = Math.min(page * PAGE_SIZE, total)

  // Build a small page-number window around the current page
  const pageWindow = useMemo(() => {
    const pages = new Set([1, totalPages])
    for (let p = Math.max(1, page - 1); p <= Math.min(totalPages, page + 1); p++) pages.add(p)
    return [...pages].sort((a, b) => a - b)
  }, [page, totalPages])

  return (
    <div className="bg-bg-canvas font-body text-on-background flex h-screen overflow-hidden">
      <Sidebar
        userName={user?.full_name || 'Doctor'}
        userRole={user?.roles?.includes('clinic_admin') ? 'Clinic Admin' : 'Lead Clinician'}
        role="doctor"
      />

      {/* Main */}
      <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top app bar */}
        <header className="flex justify-between items-center px-8 w-full h-16 sticky top-0 z-40 bg-[#FAF9F6]/80 backdrop-blur-md border-b border-slate-200">
          <div className="flex items-center gap-8 flex-1">
            <div className="relative w-full max-w-md">
              <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-lg">
                search
              </span>
              <input
                type="text"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search patients, conditions, or IDs..."
                className="w-full bg-surface-container-low rounded-input pl-10 pr-4 py-2 border-transparent focus:border-primary focus:ring-1 focus:ring-primary text-body-sm outline-none transition-all"
              />
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button type="button" className="p-2 text-slate-600 hover:text-primary hover:bg-white/50 rounded-full transition-all relative">
              <span className="material-symbols-outlined">notifications</span>
              <span className="absolute top-2 right-2 w-2 h-2 bg-risk-high rounded-full border-2 border-white"></span>
            </button>
          </div>
        </header>

        {/* Database canvas */}
        <div className="flex-1 overflow-y-auto p-8 max-w-[1440px] mx-auto w-full">
          {/* Header with title + actions */}
          <div className="flex items-baseline justify-between mb-8">
            <div>
              <h1 className="font-h1 text-h1 text-ink-primary">Patient Database</h1>
              <p className="font-body text-ink-muted mt-1">
                Manage active clinical oversight for {total.toLocaleString()} patients
              </p>
            </div>
            <div className="flex items-center gap-3">
              <button type="button" className="flex items-center gap-2 rounded-button border border-border-strong px-4 py-2 text-sm font-medium text-ink-secondary bg-surface hover:bg-surface-container-low transition-all">
                <span className="material-symbols-outlined text-base">filter_list</span>
                Filter
              </button>
              <button type="button" className="flex items-center gap-2 rounded-button border border-border-strong px-4 py-2 text-sm font-medium text-ink-secondary bg-surface hover:bg-surface-container-low transition-all">
                <span className="material-symbols-outlined text-base">download</span>
                Export CSV
              </button>
            </div>
          </div>

          {/* KPI cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-10">
            {summaryStats.map((stat, index) => (
              <div key={index} className="rounded-card bg-surface border border-border-subtle p-5 shadow-[0_2px_4px_rgba(0,0,0,0.02)]">
                <p className="font-label text-ink-muted uppercase mb-1">{stat.label}</p>
                <div className="flex items-baseline gap-2">
                  <span className={'font-stat text-stat ' + stat.valueColor}>{stat.value}</span>
                  {stat.badge && (stat.badgeStyle === 'icon' ? (
                    <span className="material-symbols-outlined text-info text-sm">{stat.badge}</span>
                  ) : (
                    <span className={stat.badgeStyle}>{stat.badge}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* Patient table */}
          <div className="bg-surface border border-border-subtle rounded-card overflow-hidden shadow-sm">
            {/* Table header */}
            <div className="grid grid-cols-12 gap-4 px-6 py-4 bg-surface-container-low border-b border-border-subtle">
              <div className="col-span-4 font-label text-ink-muted uppercase">Patient Name &amp; ID</div>
              <div className="col-span-2 font-label text-ink-muted uppercase text-center">Risk Status</div>
              <div className="col-span-3 font-label text-ink-muted uppercase">Clinical Program</div>
              <div className="col-span-2 font-label text-ink-muted uppercase">Last Contact</div>
              <div className="col-span-1 font-label text-ink-muted uppercase text-right">Action</div>
            </div>

            {/* Patient rows */}
            <div className="divide-y divide-border-subtle">
              {loading ? (
                <p className="font-body text-ink-muted text-center py-10">Loading…</p>
              ) : patients.length === 0 ? (
                <p className="font-body text-ink-muted text-center py-10">No patients found.</p>
              ) : patients.map((patient) => {
                const risk  = patient.current_risk ?? patient.risk ?? 'unknown'
                const style = riskStyles[risk] ?? riskStyles.low
                const name  = patient.full_name ?? patient.name ?? 'Unknown'
                const pid   = patient.patient_id ?? patient.id ?? '—'
                const program      = patient.program ?? patient.clinical_program ?? '—'
                const programDetail = patient.program_detail ?? patient.unit ?? ''
                const lastContact  = relativeTime(patient.last_contact_at ?? patient.last_message_at)
                const contactType  = patient.contact_type ?? patient.last_contact_type ?? ''
                return (
                  <div
                    key={pid}
                    className="grid grid-cols-12 gap-4 px-6 py-5 items-center hover:bg-surface-container-low/50 transition-all cursor-pointer relative"
                  >
                    <div className={'absolute left-0 top-2 bottom-2 w-1 rounded-r-full ' + style.bar}></div>

                    <div className="col-span-4 flex items-center gap-4">
                      <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center shrink-0 overflow-hidden">
                        {patient.avatar ? (
                          <img alt={name} src={patient.avatar} className="w-full h-full object-cover" />
                        ) : (
                          <span className="font-mono text-xs font-bold text-slate-400">{initials(name)}</span>
                        )}
                      </div>
                      <div>
                        <p className="font-h3 text-h3 text-ink-primary">{name}</p>
                        <p className="font-mono text-xs text-ink-muted">{pid}</p>
                      </div>
                    </div>

                    <div className="col-span-2 flex justify-center">
                      <span className={'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-bold uppercase tracking-wider ' + style.pill}>
                        <span className={'w-1.5 h-1.5 rounded-full ' + style.dot}></span>
                        {RISK_LABEL[risk] ?? risk}
                      </span>
                    </div>

                    <div className="col-span-3">
                      <p className="font-body text-ink-secondary">{program}</p>
                      <p className="font-body-sm text-ink-muted">{programDetail}</p>
                    </div>

                    <div className="col-span-2">
                      <p className="font-body text-ink-secondary">{lastContact}</p>
                      <p className="font-body-sm text-ink-muted">{contactType}</p>
                    </div>

                    <div className="col-span-1 text-right">
                      <button type="button" className="p-2 text-outline hover:text-primary transition-colors">
                        <span className="material-symbols-outlined">more_vert</span>
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>

            {/* Pagination footer */}
            <div className="px-6 py-4 bg-surface-container-low flex justify-between items-center border-t border-border-subtle">
              <p className="font-body-sm text-ink-muted">
                Showing <span className="font-bold text-ink-primary">{firstOnPage}–{lastOnPage}</span> of {total.toLocaleString()} patients
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage(p => p - 1)}
                  className={page <= 1 ? paginationDisabled : paginationInactive}
                >
                  <span className="material-symbols-outlined text-sm">chevron_left</span>
                </button>
                {pageWindow.map((p, i, arr) => (
                  <>
                    {i > 0 && arr[i - 1] !== p - 1 && (
                      <span key={`gap-${p}`} className="text-ink-muted px-1">…</span>
                    )}
                    <button
                      key={p}
                      type="button"
                      onClick={() => setPage(p)}
                      className={p === page ? paginationActive : paginationInactive}
                    >
                      {p}
                    </button>
                  </>
                ))}
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() => setPage(p => p + 1)}
                  className={page >= totalPages ? paginationDisabled : paginationInactive}
                >
                  <span className="material-symbols-outlined text-sm">chevron_right</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}

export default PatientDatabase