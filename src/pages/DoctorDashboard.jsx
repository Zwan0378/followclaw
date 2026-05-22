import { useEffect, useMemo, useRef, useState } from 'react'
import Sidebar from '../components/Sidebar.jsx'
import { api, openDoctorSocket, getCurrentUser } from '../lib/api'

/**
 * Doctor dashboard.
 */

// ─────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────

const RISK_STYLES = {
  high:    { bar: 'bg-risk-high',    text: 'text-risk-high',    pill: 'bg-risk-high-soft text-risk-high',    label: 'URGENT'  },
  medium:  { bar: 'bg-risk-medium',  text: 'text-risk-medium',  pill: 'bg-risk-medium-soft text-risk-medium', label: 'MEDIUM'  },
  low:     { bar: 'bg-risk-low',     text: 'text-risk-low',     pill: 'bg-risk-low-soft text-risk-low',       label: 'LOW'     },
  unknown: { bar: 'bg-slate-300',    text: 'text-slate-500',    pill: 'bg-slate-100 text-slate-600',          label: 'NEW'     },
}

const RISK_ORDER = { high: 0, medium: 1, low: 2, unknown: 3 }

function avatarFor(name, risk) {
  const bg = risk === 'high' ? 'A8362A' : risk === 'medium' ? 'B8861A' : '4A6E8E'
  return `https://ui-avatars.com/api/?name=${encodeURIComponent(name || 'P')}&background=${bg}&color=fff`
}

function relativeTime(iso) {
  if (!iso) return ''
  const ts = new Date(iso).getTime()
  const diff = Math.floor((Date.now() - ts) / 1000)
  if (diff < 60)    return `${diff}s ago`
  if (diff < 3600)  return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}


// ─────────────────────────────────────────
// Component
// ─────────────────────────────────────────

function DoctorDashboard() {
  const [conversations, setConversations] = useState([])
  const [summary, setSummary]              = useState(null)
  const [wsStatus, setWsStatus]            = useState('connecting')   // connecting | open | closed
  const [flashAlert, setFlashAlert]        = useState(null)            // newest high-risk arrival
  const [selectedId, setSelectedId]        = useState(null)            // open detail drawer
  const [selectedDetail, setSelectedDetail] = useState(null)
  const [loading, setLoading]              = useState(true)

  const flashTimerRef = useRef(null)

  // Mirror selectedId into a ref so the WS subscription (which mounts once,
  // empty deps) can always read the *current* selectedId without needing to
  // re-subscribe whenever the detail drawer opens/closes.
  const selectedIdRef = useRef(null)
  useEffect(() => { selectedIdRef.current = selectedId }, [selectedId])

  const user = useMemo(() => getCurrentUser(), [])
  const greetingName = user?.full_name || 'Doctor'

  // ── Initial data load + 3s polling fallback ──
  // Polling is a safety net: WS pushes can be missed (e.g. the Telegram bot
  // runs in a separate process from the web server, so in-memory broadcasts
  // don't cross the process boundary). Re-pulling every 3s guarantees the
  // dashboard reflects new patients within ~3s even if no WS event arrives.
  useEffect(() => {
    let cancelled = false

    const fetchData = async ({ silent } = { silent: false }) => {
      try {
        const [convs, sum] = await Promise.all([
          api.listConversations({ limit: 50 }),
          api.summary(),
        ])
        if (cancelled) return
        // Sort: high → medium → low, newest first within each
        convs.sort((a, b) => {
          const ra = RISK_ORDER[a.current_risk] ?? 9
          const rb = RISK_ORDER[b.current_risk] ?? 9
          if (ra !== rb) return ra - rb
          const ta = new Date(a.last_message_at || a.created_at).getTime()
          const tb = new Date(b.last_message_at || b.created_at).getTime()
          return tb - ta
        })
        setConversations(convs)
        setSummary(sum)
      } catch (e) {
        // Stay quiet on background polls so a transient hiccup doesn't spam
        // the console during a demo; only surface the very first load failure.
        if (!silent) console.error('Initial load failed', e)
      } finally {
        if (!cancelled && !silent) setLoading(false)
      }
    }

    // First load (shows the loading spinner)
    fetchData({ silent: false })

    // Poll every 3s in the background (no spinner, no error noise)
    const pollId = setInterval(() => fetchData({ silent: true }), 3000)

    return () => {
      cancelled = true
      clearInterval(pollId)
    }
  }, [])

  // ── WebSocket subscription ──
  useEffect(() => {
    const close = openDoctorSocket({
      onStatus: setWsStatus,

      onAlert: (payload) => {
        // payload.conversation is a ConversationListItem
        const conv = payload.conversation
        upsertConversation(conv)
        setFlashAlert(conv)
        // Re-pull summary so KPI cards reflect the new high-risk count.
        api.summary().then(setSummary).catch(() => {})

        // Auto-dismiss flash after 8s
        if (flashTimerRef.current) clearTimeout(flashTimerRef.current)
        flashTimerRef.current = setTimeout(() => setFlashAlert(null), 8000)
      },

      onMessage: (payload) => {
        // payload: { conversation_id, message, current_risk }
        // We refetch the affected conversation + selected detail (if open)
        // — simpler than reconciling local state and fast enough for MVP.
        api.listConversations({ limit: 50 }).then((convs) => {
          convs.sort((a, b) => {
            const ra = RISK_ORDER[a.current_risk] ?? 9
            const rb = RISK_ORDER[b.current_risk] ?? 9
            if (ra !== rb) return ra - rb
            const ta = new Date(a.last_message_at || a.created_at).getTime()
            const tb = new Date(b.last_message_at || b.created_at).getTime()
            return tb - ta
          })
          setConversations(convs)
        }).catch(() => {})

        const sid = selectedIdRef.current
        if (sid && sid === payload.conversation_id) {
          api.getConversation(sid).then(setSelectedDetail).catch(() => {})
        }

        api.summary().then(setSummary).catch(() => {})
      },
    })
    return close
  // Empty deps: the WS connects ONCE on mount and stays open. We read the
  // current selectedId via selectedIdRef inside onMessage, so we never need
  // to tear down and recreate the socket when the drawer opens/closes.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // ── Helpers ──
  const upsertConversation = (incoming) => {
    setConversations((prev) => {
      const existingIdx = prev.findIndex((c) => c.id === incoming.id)
      const next = existingIdx >= 0
        ? prev.map((c, i) => (i === existingIdx ? incoming : c))
        : [incoming, ...prev]
      next.sort((a, b) => {
        const ra = RISK_ORDER[a.current_risk] ?? 9
        const rb = RISK_ORDER[b.current_risk] ?? 9
        if (ra !== rb) return ra - rb
        const ta = new Date(a.last_message_at || a.created_at).getTime()
        const tb = new Date(b.last_message_at || b.created_at).getTime()
        return tb - ta
      })
      return next
    })
  }

  const openDetail = async (id) => {
    setSelectedId(id)
    setSelectedDetail(null)
    try {
      const detail = await api.getConversation(id)
      setSelectedDetail(detail)
    } catch (e) { console.error(e) }
  }

  const ack = async (id) => {
    try {
      const updated = await api.acknowledge(id)
      upsertConversation(updated)
      if (selectedId === id) setSelectedDetail((d) => d ? { ...d, is_acknowledged: true } : d)
      api.summary().then(setSummary).catch(() => {})
    } catch (e) { console.error(e) }
  }

  // ── KPIs ──
  const kpis = [
    {
      label: 'Urgent Alerts',
      value: String(summary?.unacknowledged_high_risk ?? 0),
      valueColor:  'text-risk-high',
      borderColor: 'border-risk-high',
      trendIcon:   'priority_high',
      trendText:   `${summary?.high_risk_count ?? 0} high-risk total`,
      trendColor:  'text-risk-high',
    },
    {
      label: 'Active Conversations',
      value: String(summary?.active_conversations ?? 0),
      valueColor:  'text-primary',
      borderColor: 'border-primary',
      trendIcon:   'forum',
      trendText:   `${summary?.total_patients ?? 0} patients`,
      trendColor:  'text-primary',
    },
    {
      label: 'Live Connection',
      value: wsStatus === 'open' ? 'ON' : '—',
      valueColor:  wsStatus === 'open' ? 'text-risk-low' : 'text-ink-muted',
      borderColor: wsStatus === 'open' ? 'border-risk-low' : 'border-slate-300',
      trendIcon:   wsStatus === 'open' ? 'wifi' : 'wifi_off',
      trendText:   wsStatus === 'open' ? 'Receiving real-time alerts' : 'Reconnecting…',
      trendColor:  wsStatus === 'open' ? 'text-risk-low' : 'text-ink-muted',
    },
  ]

  // Risk profile data (right-hand donut)
  const totalActive = summary?.active_conversations || 0
  const high = summary?.high_risk_count    || 0
  const med  = summary?.medium_risk_count  || 0
  const low  = summary?.low_risk_count     || 0
  const pct = (n) => totalActive ? Math.round((n / totalActive) * 100) : 0
  const riskProfile = [
    { label: `Stable (${pct(low)}%)`,   count: low, color: 'bg-risk-low'    },
    { label: `Monitor (${pct(med)}%)`,  count: med, color: 'bg-risk-medium' },
    { label: `Critical (${pct(high)}%)`,count: high,color: 'bg-risk-high'   },
  ]

  return (
    <div className="bg-bg-canvas font-body text-on-background min-h-screen flex">
      <Sidebar
        userName={user?.full_name || 'Dr. Aris Thorne'}
        userRole={user?.role === 'clinic_admin' ? 'Chief Medical Officer' : 'Doctor'}
        role="doctor"
      />

      <main className="flex-1 min-w-0">
        {/* Top app bar with search */}
        <header className="flex justify-between items-center px-8 w-full h-16 sticky top-0 z-40 bg-[#FAF9F6]/80 backdrop-blur-md border-b border-slate-200">
          <div className="flex items-center gap-8 flex-1">
            <div className="relative w-full max-w-md">
              <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline">
                search
              </span>
              <input
                type="text"
                placeholder="Search patients, vitals, or reports..."
                className="w-full bg-surface-container-low border-none rounded-input pl-10 pr-4 py-2 focus:ring-1 focus:ring-primary text-body-sm outline-none"
              />
            </div>
          </div>
          {/* WS status pill */}
          <div className={`hidden md:flex items-center gap-2 px-3 py-1 rounded-full text-label ${
            wsStatus === 'open' ? 'bg-risk-low-soft text-risk-low' : 'bg-slate-100 text-slate-500'
          }`}>
            <div className={`w-1.5 h-1.5 rounded-full ${wsStatus === 'open' ? 'bg-risk-low animate-pulse' : 'bg-slate-400'}`}></div>
            <span>{wsStatus === 'open' ? 'LIVE' : 'OFFLINE'}</span>
          </div>
        </header>

        {/* Flash alert banner */}
        {flashAlert && (
          <div className="mx-8 mt-4 p-4 rounded-squircle bg-risk-high-soft border-l-4 border-risk-high flex items-center gap-4 shadow-md animate-[slideIn_0.3s_ease-out]">
            <div className="w-10 h-10 rounded-full bg-risk-high flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-white">warning</span>
            </div>
            <div className="flex-1">
              <p className="font-h3 text-risk-high text-[15px]">
                New urgent alert — {flashAlert.patient.full_name}
              </p>
              <p className="text-body-sm text-ink-secondary">
                {flashAlert.risk_reason || 'High-risk symptoms reported'}
              </p>
            </div>
            <button
              onClick={() => openDetail(flashAlert.id)}
              className="px-4 py-2 bg-risk-high text-white rounded-button text-body-sm font-medium hover:opacity-90"
            >
              Review
            </button>
            <button
              onClick={() => setFlashAlert(null)}
              className="p-1 text-ink-muted hover:text-ink-primary"
            >
              <span className="material-symbols-outlined">close</span>
            </button>
          </div>
        )}

        {/* Main content area */}
        <div className="p-8 max-w-[1440px] mx-auto">
          {/* Greeting header */}
          <div className="mb-10">
            <h1 className="font-display-sm text-display-sm text-ink-primary mb-1">
              Good morning, {greetingName}
            </h1>
            <p className="font-body text-body-lg text-ink-muted">
              {summary?.unacknowledged_high_risk
                ? `You have ${summary.unacknowledged_high_risk} urgent review request${summary.unacknowledged_high_risk > 1 ? 's' : ''} requiring attention.`
                : 'No urgent alerts. All active conversations are within expected ranges.'}
            </p>
          </div>

          {/* KPI cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-space-6 mb-space-8">
            {kpis.map((kpi, index) => (
              <div
                key={index}
                className={`bg-bg-surface p-space-5 rounded-squircle shadow-sm border-l-4 ${kpi.borderColor} flex flex-col justify-between`}
              >
                <div>
                  <p className="font-label text-label text-ink-muted uppercase mb-1">{kpi.label}</p>
                  <div className="flex items-baseline gap-2">
                    <p className={`font-stat text-stat ${kpi.valueColor}`}>{kpi.value}</p>
                  </div>
                </div>
                <div className={`flex items-center gap-2 mt-4 text-body-sm ${kpi.trendColor} font-medium`}>
                  <span className="material-symbols-outlined">{kpi.trendIcon}</span>
                  <span>{kpi.trendText}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Two-column layout: Conversations + Risk Profile */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-6">
            {/* Left column */}
            <div className="lg:col-span-8 space-y-space-6">
              {/* Conversation list */}
              <section className="bg-bg-surface rounded-squircle shadow-sm overflow-hidden">
                <div className="px-space-5 py-space-4 border-b border-surface-container flex justify-between items-center">
                  <h3 className="font-h3 text-h3 text-ink-primary">Patient Conversations</h3>
                  <span className="text-body-sm text-ink-muted">{conversations.length} total</span>
                </div>

                {loading && (
                  <div className="p-space-6 text-center text-body-sm text-ink-muted">Loading…</div>
                )}

                {!loading && conversations.length === 0 && (
                  <div className="p-space-6 text-center">
                    <p className="text-body-sm text-ink-muted">No conversations yet.</p>
                    <p className="text-body-sm text-ink-muted mt-2">
                      Start the Telegram bot and message it to see live triage in action.
                    </p>
                  </div>
                )}

                <div className="divide-y divide-surface-container">
                  {conversations.map((c) => {
                    const style = RISK_STYLES[c.current_risk] || RISK_STYLES.unknown
                    const isUnack = !c.is_acknowledged && c.current_risk === 'high'
                    return (
                      <div
                        key={c.id}
                        onClick={() => openDetail(c.id)}
                        className={`p-space-5 flex items-center justify-between hover:bg-surface-bright transition-colors cursor-pointer ${
                          isUnack ? 'bg-risk-high-soft/40' : ''
                        }`}
                      >
                        <div className="flex items-center gap-space-4 min-w-0 flex-1">
                          <div className={`w-1 ${style.bar} h-12 rounded-full shrink-0`}></div>
                          <img
                            alt={c.patient.full_name}
                            src={avatarFor(c.patient.full_name, c.current_risk)}
                            className="w-12 h-12 rounded-full object-cover shrink-0"
                          />
                          <div className="min-w-0">
                            <p className="font-body-lg font-semibold text-ink-primary truncate">
                              {c.patient.full_name}
                            </p>
                            <p className="text-body-sm text-ink-muted truncate">
                              {c.risk_reason || 'No assessment yet'}
                            </p>
                          </div>
                        </div>
                        <div className="flex items-center gap-space-6 shrink-0">
                          <div className="text-right hidden md:block">
                            <p className="text-body-sm text-ink-muted">{relativeTime(c.last_message_at)}</p>
                            <p className="text-body-sm text-ink-muted">{c.message_count} msgs</p>
                          </div>
                          <div className={`px-3 py-1 ${style.pill} rounded-full text-label flex items-center gap-1`}>
                            <div className={`w-1.5 h-1.5 rounded-full ${style.bar}`}></div>
                            {style.label}
                          </div>
                          <button className="p-2 text-outline hover:text-primary">
                            <span className="material-symbols-outlined">chevron_right</span>
                          </button>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </section>
            </div>

            {/* Right column: Risk Profile */}
            <div className="lg:col-span-4 space-y-space-6">
              <section className="bg-bg-surface p-space-5 rounded-squircle shadow-sm border border-slate-200">
                <h3 className="font-h3 text-h3 text-ink-primary mb-6">Risk Profile</h3>
                <div className="flex flex-col items-center justify-center py-4">
                  <div className="relative w-40 h-40 flex items-center justify-center">
                    {/* Donut chart SVG */}
                    <svg className="w-full h-full -rotate-90" viewBox="0 0 36 36">
                      <circle cx="18" cy="18" fill="transparent" r="15.915" stroke="#E5F1E9" strokeWidth="3" />
                      <circle cx="18" cy="18" fill="transparent" r="15.915" stroke="#2F7D4E" strokeDasharray={`${pct(low)} ${100 - pct(low)}`} strokeDashoffset="0" strokeWidth="3" />
                      <circle cx="18" cy="18" fill="transparent" r="15.915" stroke="#B8861A" strokeDasharray={`${pct(med)} ${100 - pct(med)}`} strokeDashoffset={`-${pct(low)}`} strokeWidth="3" />
                      <circle cx="18" cy="18" fill="transparent" r="15.915" stroke="#A8362A" strokeDasharray={`${pct(high)} ${100 - pct(high)}`} strokeDashoffset={`-${pct(low) + pct(med)}`} strokeWidth="3" />
                    </svg>
                    <div className="absolute flex flex-col items-center">
                      <span className="font-display-sm text-h1 text-ink-primary">{totalActive}</span>
                      <span className="text-label text-ink-muted">Active</span>
                    </div>
                  </div>
                </div>
                <div className="space-y-3 mt-6">
                  {riskProfile.map((item, index) => (
                    <div key={index} className="flex justify-between items-center">
                      <div className="flex items-center gap-2">
                        <div className={`w-3 h-3 rounded-full ${item.color}`}></div>
                        <span className="text-body-sm text-ink-secondary">{item.label}</span>
                      </div>
                      <span className="text-body-sm font-semibold">{item.count}</span>
                    </div>
                  ))}
                </div>
              </section>

              {/* Telegram instructions card */}
              <section className="bg-bg-sunken p-space-5 rounded-squircle border border-border-subtle">
                <div className="flex items-center gap-3 mb-3">
                  <span className="material-symbols-outlined text-primary">send</span>
                  <h3 className="font-h3 text-h3 text-ink-primary">Try It Yourself</h3>
                </div>
                <p className="text-body-sm text-ink-secondary mb-2">
                  Open Telegram and message the bot. The AI will reply and your message
                  will appear here in real time.
                </p>
                <p className="text-label text-ink-muted">
                  Demo bot: see <code className="bg-surface-container px-1 rounded">.env</code>'s
                  TELEGRAM_BOT_TOKEN config
                </p>
              </section>
            </div>
          </div>
        </div>
      </main>

      {/* Detail drawer */}
      {selectedId && (
        <DetailDrawer
          conversationId={selectedId}
          detail={selectedDetail}
          onClose={() => { setSelectedId(null); setSelectedDetail(null) }}
          onAcknowledge={() => ack(selectedId)}
        />
      )}

      {/* slideIn keyframe inline (avoids modifying global css) */}
      <style>{`
        @keyframes slideIn {
          from { transform: translateY(-12px); opacity: 0; }
          to   { transform: translateY(0);     opacity: 1; }
        }
      `}</style>
    </div>
  )
}


// ─────────────────────────────────────────
// Detail drawer (right-side panel)
// ─────────────────────────────────────────

function DetailDrawer({ conversationId, detail, onClose, onAcknowledge }) {
  if (!conversationId) return null

  const style = detail
    ? RISK_STYLES[detail.current_risk] || RISK_STYLES.unknown
    : RISK_STYLES.unknown

  return (
    <>
      {/* Backdrop */}
      <div
        onClick={onClose}
        className="fixed inset-0 bg-black/30 z-50"
      />
      {/* Panel */}
      <aside className="fixed top-0 right-0 bottom-0 w-full max-w-[480px] bg-bg-surface z-50 shadow-2xl flex flex-col">
        <div className="px-space-5 py-space-4 border-b border-surface-container flex items-center justify-between">
          <div className="min-w-0">
            <h3 className="font-h3 text-h3 text-ink-primary truncate">
              {detail?.patient?.full_name || 'Loading…'}
            </h3>
            <p className="text-body-sm text-ink-muted">
              {detail
                ? <>Telegram: @{detail.patient.telegram_username || '—'}</>
                : null}
            </p>
          </div>
          <button onClick={onClose} className="p-2 text-ink-muted hover:text-ink-primary">
            <span className="material-symbols-outlined">close</span>
          </button>
        </div>

        {/* Risk summary */}
        {detail && (
          <div className={`px-space-5 py-space-4 ${style.pill}`}>
            <div className="flex items-center justify-between">
              <div>
                <p className="font-label text-label uppercase opacity-80">Current Risk</p>
                <p className={`font-h3 text-h3 ${style.text}`}>{style.label}</p>
              </div>
              {detail.current_risk === 'high' && !detail.is_acknowledged && (
                <button
                  onClick={onAcknowledge}
                  className="px-4 py-2 bg-white text-risk-high rounded-button text-body-sm font-medium hover:bg-slate-50 shadow-sm"
                >
                  Mark as seen
                </button>
              )}
              {detail.is_acknowledged && (
                <span className="text-label uppercase opacity-70 flex items-center gap-1">
                  <span className="material-symbols-outlined text-[16px]">check_circle</span>
                  Acknowledged
                </span>
              )}
            </div>
            {detail.risk_reason && (
              <p className="text-body-sm mt-2 opacity-90">{detail.risk_reason}</p>
            )}
          </div>
        )}

        {/* Message log */}
        <div className="flex-1 overflow-y-auto p-space-5 space-y-3">
          {!detail && (
            <p className="text-body-sm text-ink-muted text-center">Loading conversation…</p>
          )}
          {detail?.messages?.length === 0 && (
            <p className="text-body-sm text-ink-muted text-center">No messages yet.</p>
          )}
          {detail?.messages?.map((m) => (
            <div
              key={m.id}
              className={`flex ${m.direction === 'inbound' ? 'justify-start' : 'justify-end'}`}
            >
              <div className={`max-w-[78%] px-3 py-2 rounded-2xl text-body-sm ${
                m.direction === 'inbound'
                  ? 'bg-surface-container text-ink-primary rounded-bl-sm'
                  : 'bg-primary text-on-primary rounded-br-sm'
              }`}>
                <p>{m.content}</p>
                <p className={`text-[10px] mt-1 opacity-60`}>
                  {new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </p>
              </div>
            </div>
          ))}
        </div>
      </aside>
    </>
  )
}

export default DoctorDashboard
