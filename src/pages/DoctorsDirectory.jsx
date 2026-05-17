import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useLocation, Link } from 'react-router-dom'
import { api, getCurrentUser, logout } from '../lib/api'

function DoctorsDirectory() {
  const navigate  = useNavigate()
  const location  = useLocation()
  const isActive  = (path) => location.pathname === path

  const currentUser = useMemo(() => getCurrentUser(), [])
  const adminName   = currentUser?.full_name || 'Administrator'

  const [doctors,      setDoctors]      = useState([])
  const [loading,      setLoading]      = useState(true)
  const [searchInput,  setSearchInput]  = useState('')
  const [search,       setSearch]       = useState('')

  useEffect(() => {
    api.listDoctors()
      .then((data) => setDoctors(Array.isArray(data) ? data : (data?.items ?? [])))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  // Debounce search
  useEffect(() => {
    const t = setTimeout(() => setSearch(searchInput.trim().toLowerCase()), 300)
    return () => clearTimeout(t)
  }, [searchInput])

  const filtered = useMemo(() => {
    if (!search) return doctors
    return doctors.filter(
      (d) =>
        (d.full_name ?? '').toLowerCase().includes(search) ||
        (d.email ?? '').toLowerCase().includes(search) ||
        (d.department ?? '').toLowerCase().includes(search),
    )
  }, [doctors, search])

  const navItems = [
    { path: '/admin-dashboard', label: 'Overview',    icon: 'dashboard' },
    { path: '/invitations',     label: 'Invitations', icon: 'person_add' },
    { path: '/doctors',         label: 'Doctors',     icon: 'stethoscope' },
  ]

  const activeNavClass   = 'flex items-center gap-3 px-4 py-3 bg-white text-emerald-900 shadow-sm border-r-4 border-emerald-800 transition-all duration-200 ease-in-out font-semibold w-full'
  const inactiveNavClass = 'flex items-center gap-3 px-4 py-3 text-emerald-800/60 hover:bg-white/50 transition-all duration-200 ease-in-out w-full'
  const bottomBtnClass   = 'flex items-center gap-3 px-4 py-3 text-emerald-800/60 hover:bg-white/50 transition-all duration-200 w-full'

  return (
    <div className="font-body text-ink-primary antialiased">
      <div className="flex min-h-screen">
        {/* Sidebar */}
        <aside className="hidden md:flex flex-col h-screen sticky left-0 top-0 pt-6 pb-8 bg-emerald-50 w-64 border-r border-emerald-100 transition-all duration-200 ease-in-out font-sans text-sm tracking-tight z-50">
          <div className="px-6 mb-10 flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-primary flex items-center justify-center text-on-primary">
              <span className="material-symbols-outlined">medical_services</span>
            </div>
            <div>
              <h2 className="font-display-sm text-lg text-emerald-900 leading-tight">Operations</h2>
              <p className="text-[10px] uppercase tracking-widest text-emerald-800/60">Central Command</p>
            </div>
          </div>

          <nav className="flex-1 px-4 space-y-1">
            {navItems.map((item) => (
              <Link
                key={item.path}
                to={item.path}
                className={isActive(item.path) ? activeNavClass : inactiveNavClass}
              >
                <span className="material-symbols-outlined">{item.icon}</span>
                <span>{item.label}</span>
              </Link>
            ))}
          </nav>

          <div className="px-4 mt-auto pt-6 border-t border-emerald-100/50 space-y-1">
            <button type="button" className={bottomBtnClass}>
              <span className="material-symbols-outlined">help_center</span>
              <span>Support</span>
            </button>
            <button type="button" onClick={() => { logout(); navigate('/login') }} className={bottomBtnClass}>
              <span className="material-symbols-outlined">logout</span>
              <span>Logout</span>
            </button>
          </div>
        </aside>

        {/* Main */}
        <main className="flex-1 flex flex-col min-w-0">
          {/* Top bar */}
          <header className="flex justify-between items-center w-full px-8 py-3 sticky top-0 z-40 bg-emerald-50/50 backdrop-blur-md border-b border-emerald-100/20 shadow-sm">
            <div className="flex items-center gap-6">
              <h1 className="font-display-sm text-2xl font-bold text-emerald-900">FollowClaw</h1>
              <div className="relative hidden lg:block">
                <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-emerald-800/40">search</span>
                <input
                  type="text"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  placeholder="Search doctors..."
                  className="bg-white/50 border-none rounded-full pl-10 pr-4 py-2 text-sm focus:ring-2 focus:ring-primary w-64 transition-all outline-none"
                />
              </div>
            </div>
            <div className="flex items-center gap-3 pl-2">
              <span className="font-display-sm italic text-lg text-emerald-900">{adminName}</span>
              <img
                alt={adminName}
                className="w-10 h-10 rounded-full object-cover ring-2 ring-emerald-100 shadow-sm"
                src={`https://ui-avatars.com/api/?name=${encodeURIComponent(adminName)}&background=1F4D3F&color=fff`}
              />
            </div>
          </header>

          {/* Content */}
          <div className="p-8 lg:px-12 max-w-[1440px] mx-auto w-full space-y-6">
            <div className="flex flex-col gap-1">
              <h2 className="font-display-sm text-display-sm text-primary">Doctors Directory</h2>
              <p className="text-ink-secondary text-body-sm font-medium tracking-wide">
                {loading ? 'Loading…' : `${filtered.length} of ${doctors.length} practitioners`}
              </p>
            </div>

            <div className="bg-white rounded-squircle shadow-[0_4px_20px_-4px_rgba(2,54,41,0.08)] border border-white overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-surface-container-low">
                      <th className="px-8 py-4 text-label font-label text-ink-muted uppercase text-xs tracking-wider">Practitioner</th>
                      <th className="px-8 py-4 text-label font-label text-ink-muted uppercase text-xs tracking-wider">Department</th>
                      <th className="px-8 py-4 text-label font-label text-ink-muted uppercase text-xs tracking-wider">Follow-ups</th>
                      <th className="px-8 py-4 text-label font-label text-ink-muted uppercase text-xs tracking-wider">Efficiency</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-surface-container">
                    {loading && (
                      <tr><td colSpan="4" className="px-8 py-10 text-center font-body text-ink-muted">Loading…</td></tr>
                    )}
                    {!loading && filtered.length === 0 && (
                      <tr><td colSpan="4" className="px-8 py-10 text-center font-body text-ink-muted">No doctors found.</td></tr>
                    )}
                    {filtered.map((doc) => {
                      const name       = doc.full_name  ?? '—'
                      const department = doc.department ?? '—'
                      const efficiency = doc.efficiency ?? null
                      const avatar     = `https://ui-avatars.com/api/?name=${encodeURIComponent(name)}&background=023629&color=fff`
                      return (
                        <tr key={doc.id} className="hover:bg-emerald-50/20 transition-colors">
                          <td className="px-8 py-5">
                            <div className="flex items-center gap-4">
                              <img alt={name} src={avatar} className="w-10 h-10 rounded-full object-cover" />
                              <div className="flex flex-col">
                                <span className="font-semibold text-primary">{name}</span>
                                <span className="text-body-sm text-ink-muted">{doc.email ?? '—'}</span>
                              </div>
                            </div>
                          </td>
                          <td className="px-8 py-5">
                            <span className="px-3 py-1 rounded-full text-body-sm font-medium bg-brand-primary-soft text-primary">
                              {department}
                            </span>
                          </td>
                          <td className="px-8 py-5">
                            <span className="font-mono text-primary font-medium">{doc.follow_ups ?? '—'}</span>
                          </td>
                          <td className="px-8 py-5">
                            {efficiency !== null ? (
                              <div className="flex items-center gap-2">
                                <div className="w-24 h-2 bg-surface-container rounded-full overflow-hidden">
                                  <div className="bg-risk-low h-full" style={{ width: efficiency + '%' }}></div>
                                </div>
                                <span className="text-body-sm font-semibold text-risk-low">{efficiency}%</span>
                              </div>
                            ) : <span className="text-ink-muted">—</span>}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  )
}

export default DoctorsDirectory
