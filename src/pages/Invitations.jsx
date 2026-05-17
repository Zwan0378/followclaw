import { useEffect, useState } from 'react'
import { useNavigate, useLocation, Link } from 'react-router-dom'
import { api, getCurrentUser, logout } from '../lib/api'

const FOUNDING_ADMIN_EMAIL = 'admin@followclaw.demo'

const STATUS_STYLE = {
  pending: 'bg-risk-medium-soft text-risk-medium',
  used:    'bg-risk-low-soft text-risk-low',
  expired: 'bg-surface-container-low text-ink-muted',
  revoked: 'bg-risk-high-soft text-risk-high',
}

function Invitations() {
  const navigate = useNavigate()
  const location = useLocation()
  const isActive = (path) => location.pathname === path

  const currentUser = getCurrentUser()
  const adminName     = currentUser?.full_name || 'Admin'
  const adminInitials = adminName.split(' ').map(s => s[0]).join('').slice(0, 2).toUpperCase()
  const isFoundingAdmin = currentUser?.email === FOUNDING_ADMIN_EMAIL

  // Multi-role-aware checkboxes
  const [grantDoctor, setGrantDoctor] = useState(true)
  const [grantAdmin,  setGrantAdmin]  = useState(false)
  const [inviteeEmail, setInviteeEmail] = useState('')
  const [code,        setCode]        = useState('')
  const [copied,      setCopied]      = useState(false)
  const [history,     setHistory]     = useState([])
  const [historyLoading, setHistoryLoading] = useState(true)
  const [generating,  setGenerating]  = useState(false)
  const [genError,    setGenError]    = useState('')

  // Cannot grant admin role unless you ARE the founding admin
  const canGrantAdmin = isFoundingAdmin

  const grantedRoles = [
    grantDoctor && 'doctor',
    grantAdmin  && 'clinic_admin',
  ].filter(Boolean)

  // Load invitation history on mount
  useEffect(() => {
    api.listInvitations()
      .then((data) => setHistory(Array.isArray(data) ? data : (data?.items ?? [])))
      .catch(() => {})
      .finally(() => setHistoryLoading(false))
  }, [])

  const handleGenerate = async () => {
    if (grantedRoles.length === 0) { setGenError('Pick at least one role to grant.'); return }
    setGenError('')
    setGenerating(true)
    try {
      const result = await api.createInvitation({
        roles: grantedRoles,
        invitee_email: inviteeEmail.trim() || null,
      })
      setCode(result.code)
      setCopied(false)
      setHistory((prev) => [result, ...prev])
    } catch (err) {
      setGenError(err.detail?.detail || err.message || 'Failed to generate code.')
    } finally {
      setGenerating(false)
    }
  }

  const handleCopy = async () => {
    if (!code) return
    try {
      await navigator.clipboard.writeText(code)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      // older browsers
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const navItems = [
    { path: '/admin-dashboard', label: 'Overview',    icon: 'dashboard' },
    { path: '/invitations',     label: 'Invitations', icon: 'person_add' },
  ]

  return (
    <div className="bg-bg-canvas text-ink-primary font-body antialiased min-h-screen flex">
      {/* Sidebar */}
      <aside className="w-64 bg-bg-surface border-r border-border-subtle p-space-6 flex flex-col">
        <div className="font-display-lg text-h1 text-primary mb-space-8">FollowClaw</div>

        <div className="flex items-center gap-space-3 mb-space-8 p-space-3 rounded-xl bg-surface-container-low">
          <div className="w-10 h-10 rounded-full bg-primary text-white flex items-center justify-center font-medium">
            {adminInitials}
          </div>
          <div className="flex-1 min-w-0">
            <p className="font-body text-body-sm font-medium truncate">{adminName}</p>
            <p className="font-body-sm text-ink-muted text-[12px] truncate">
              {isFoundingAdmin ? 'Founding Admin' : 'Clinic Admin'}
            </p>
          </div>
        </div>

        <nav className="flex-1 space-y-space-1">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`flex items-center gap-space-3 h-11 px-space-3 rounded-xl transition-all ${
                isActive(item.path)
                  ? 'bg-brand-primary-soft text-primary font-medium'
                  : 'text-ink-secondary hover:bg-surface-container-low'
              }`}
            >
              <span className="material-symbols-outlined text-[20px]">{item.icon}</span>
              <span className="font-body text-body-sm">{item.label}</span>
            </Link>
          ))}
        </nav>

        <div className="space-y-space-1 pt-space-4 border-t border-border-subtle">
          <button className="w-full flex items-center gap-space-3 h-11 px-space-3 rounded-xl text-ink-secondary hover:bg-surface-container-low transition-all">
            <span className="material-symbols-outlined text-[20px]">settings</span>
            <span className="font-body text-body-sm">Settings</span>
          </button>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-space-3 h-11 px-space-3 rounded-xl text-ink-secondary hover:bg-surface-container-low transition-all"
          >
            <span className="material-symbols-outlined text-[20px]">logout</span>
            <span className="font-body text-body-sm">Log out</span>
          </button>
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 p-space-8 max-w-[1200px]">
        <header className="mb-space-6">
          <h1 className="font-display-sm text-display-sm text-primary mb-space-2">Invite a New Member</h1>
          <p className="font-body text-ink-secondary">
            Issue an invitation code that grants doctor, admin, or both. Codes are single-use, expire after 7 days, and cryptographically bind the invitee to your clinic on registration.
          </p>
        </header>

        {/* Generator card */}
        <section className="bg-bg-surface rounded-xl border border-border-subtle p-space-6 mb-space-6 shadow-sm">
          <h2 className="font-h3 text-h3 text-primary mb-space-4">Generate Invitation</h2>

          <div className="space-y-space-5">
            {/* Role grants */}
            <div className="space-y-space-2">
              <label className="font-label text-label text-ink-muted uppercase tracking-wider">
                Roles to Grant
              </label>
              <div className="grid grid-cols-2 gap-space-3">
                {/* Doctor */}
                <label className="cursor-pointer">
                  <input
                    type="checkbox"
                    checked={grantDoctor}
                    onChange={(e) => setGrantDoctor(e.target.checked)}
                    className="hidden"
                  />
                  <div className={`flex items-center gap-space-3 h-14 px-space-4 rounded-xl border-2 transition-all ${
                    grantDoctor
                      ? 'border-primary bg-brand-primary-soft'
                      : 'border-border-subtle bg-surface-container-low'
                  }`}>
                    <span className={`material-symbols-outlined text-[22px] ${grantDoctor ? 'text-primary' : 'text-ink-muted'}`}>
                      medical_services
                    </span>
                    <div className="flex-1">
                      <p className={`font-body text-body-sm font-medium ${grantDoctor ? 'text-primary' : 'text-ink-secondary'}`}>
                        Doctor
                      </p>
                      <p className="font-body-sm text-ink-muted text-[11px]">Patient triage access</p>
                    </div>
                    {grantDoctor && (
                      <span className="material-symbols-outlined text-primary text-[20px]">check_circle</span>
                    )}
                  </div>
                </label>

                {/* Admin */}
                <label className={`${canGrantAdmin ? 'cursor-pointer' : 'cursor-not-allowed opacity-50'}`}>
                  <input
                    type="checkbox"
                    checked={grantAdmin}
                    disabled={!canGrantAdmin}
                    onChange={(e) => setGrantAdmin(e.target.checked)}
                    className="hidden"
                  />
                  <div className={`flex items-center gap-space-3 h-14 px-space-4 rounded-xl border-2 transition-all ${
                    grantAdmin
                      ? 'border-primary bg-brand-primary-soft'
                      : 'border-border-subtle bg-surface-container-low'
                  }`}>
                    <span className={`material-symbols-outlined text-[22px] ${grantAdmin ? 'text-primary' : 'text-ink-muted'}`}>
                      admin_panel_settings
                    </span>
                    <div className="flex-1">
                      <p className={`font-body text-body-sm font-medium ${grantAdmin ? 'text-primary' : 'text-ink-secondary'}`}>
                        Admin
                      </p>
                      <p className="font-body-sm text-ink-muted text-[11px]">
                        {canGrantAdmin ? 'Clinic administration' : 'Founding admin only'}
                      </p>
                    </div>
                    {grantAdmin && (
                      <span className="material-symbols-outlined text-primary text-[20px]">check_circle</span>
                    )}
                  </div>
                </label>
              </div>
              {!canGrantAdmin && (
                <p className="font-body-sm text-ink-muted text-[12px] pt-space-1">
                  Only the founding admin can grant the Admin role to others.
                </p>
              )}
            </div>

            {/* Invitee email */}
            <div className="space-y-space-1">
              <label className="font-label text-label text-ink-muted uppercase tracking-wider" htmlFor="invitee_email">
                Invitee Email (optional)
              </label>
              <input
                id="invitee_email"
                type="email"
                value={inviteeEmail}
                onChange={(e) => setInviteeEmail(e.target.value)}
                placeholder="colleague@yourclinic.com"
                className="w-full h-12 px-space-4 bg-surface-container-low border-none rounded-xl focus:ring-2 focus:ring-primary/20 transition-all font-body text-body outline-none placeholder:text-ink-muted/50"
              />
              <p className="font-body-sm text-ink-muted text-[12px] pt-space-1">
                Adding the email lets us track who claimed each code.
              </p>
            </div>

            {genError && (
              <p className="font-body-sm text-risk-high text-[13px]">{genError}</p>
            )}
            <button
              onClick={handleGenerate}
              disabled={generating}
              className="h-12 px-space-6 bg-primary text-white rounded-xl font-body text-body font-medium hover:bg-primary/90 transition-all flex items-center gap-space-2 disabled:opacity-60 disabled:cursor-not-allowed"
            >
              <span className="material-symbols-outlined text-[20px]">key</span>
              {generating ? 'Generating…' : 'Generate Code'}
            </button>

            {code && (
              <div className="bg-brand-primary-soft rounded-xl p-space-5 border border-primary/20">
                <p className="font-label text-label text-ink-muted uppercase tracking-wider mb-space-2">
                  New invitation code · grants {grantedRoles.join(' + ')}
                </p>
                <div className="flex items-center gap-space-3">
                  <code className="flex-1 font-mono text-display-sm text-primary tracking-widest">
                    {code}
                  </code>
                  <button
                    onClick={handleCopy}
                    className="h-10 px-space-4 bg-bg-surface text-ink-primary rounded-lg border border-border-subtle hover:bg-surface-container-low transition-all font-body text-body-sm flex items-center gap-space-2"
                  >
                    <span className="material-symbols-outlined text-[18px]">
                      {copied ? 'check' : 'content_copy'}
                    </span>
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                </div>
                <p className="font-body-sm text-ink-secondary text-[13px] pt-space-3">
                  Share through a secure channel. The recipient enters this on the registration page — their granted roles are determined by this code.
                </p>
              </div>
            )}
          </div>
        </section>

        {/* History */}
        <section className="bg-bg-surface rounded-xl border border-border-subtle p-space-6 shadow-sm">
          <h2 className="font-h3 text-h3 text-primary mb-space-4">Recent Invitations</h2>
          {historyLoading ? (
            <p className="font-body text-ink-muted text-center py-space-8">Loading…</p>
          ) : history.length === 0 ? (
            <p className="font-body text-ink-muted text-center py-space-8">No invitations issued yet.</p>
          ) : (
            <div className="overflow-hidden rounded-xl border border-border-subtle">
              <table className="w-full text-left">
                <thead className="bg-surface-container-low">
                  <tr>
                    <th className="font-label text-label text-ink-muted uppercase tracking-wider px-space-4 py-space-3">Code</th>
                    <th className="font-label text-label text-ink-muted uppercase tracking-wider px-space-4 py-space-3">Invitee</th>
                    <th className="font-label text-label text-ink-muted uppercase tracking-wider px-space-4 py-space-3">Roles</th>
                    <th className="font-label text-label text-ink-muted uppercase tracking-wider px-space-4 py-space-3">Issued</th>
                    <th className="font-label text-label text-ink-muted uppercase tracking-wider px-space-4 py-space-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-subtle">
                  {history.map((row, i) => {
                    const issued = row.date ?? (row.created_at ? new Date(row.created_at).toLocaleDateString() : '—')
                    const roles  = row.roles ?? []
                    return (
                      <tr key={row.id ?? i} className="hover:bg-surface-container-low/50 transition">
                        <td className="font-mono text-body-sm text-ink-primary px-space-4 py-space-3 tracking-wider">{row.code}</td>
                        <td className="font-body text-body-sm text-ink-secondary px-space-4 py-space-3">{row.email ?? row.invitee_email ?? '—'}</td>
                        <td className="px-space-4 py-space-3">
                          <div className="flex gap-space-1 flex-wrap">
                            {roles.map(r => (
                              <span key={r} className="inline-flex items-center px-space-2 py-0.5 rounded-full bg-brand-primary-soft text-primary text-[11px] font-medium">
                                {r}
                              </span>
                            ))}
                          </div>
                        </td>
                        <td className="font-body text-body-sm text-ink-muted px-space-4 py-space-3">{issued}</td>
                        <td className="px-space-4 py-space-3">
                          <span className={`inline-flex items-center px-space-2 py-1 rounded-full font-body-sm text-[12px] font-medium ${STATUS_STYLE[row.status] ?? ''}`}>
                            {row.status}
                          </span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}

export default Invitations