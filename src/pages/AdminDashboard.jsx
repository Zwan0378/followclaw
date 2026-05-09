import { useNavigate, useLocation, Link } from 'react-router-dom'

function AdminDashboard() {
  const navigate = useNavigate()
  const location = useLocation()

  const isActive = (path) => location.pathname === path

  // Sidebar nav items for admin.
  // Every clinic_admin sees Invitations — they can issue doctor invites.
  // The Invitations page itself further gates the "Invite Admin" tab so
  // only the founding admin sees it.
  const navItems = [
    { path: '/admin-dashboard', label: 'Overview',    icon: 'dashboard' },
    { path: '/invitations',     label: 'Invitations', icon: 'person_add' },
  ]

  // KPI metrics
  const kpis = [
    { label: 'Active Patients', value: '1,284', change: '+12%', changeColor: 'text-risk-low font-semibold' },
    { label: 'Active Doctors', value: '42', change: 'Stable', changeColor: 'text-ink-secondary' },
    { label: 'Follow-ups this period', value: '856', change: '-3%', changeColor: 'text-risk-medium font-semibold' },
    { label: 'Platform Fee', value: '$50', change: '/ Monthly', changeColor: 'text-ink-secondary', highlighted: true },
  ]

  // Top doctors data
  const doctors = [
    {
      name: 'Dr. Julianne Moore',
      email: 'Julianne.m@followclaw.com',
      department: 'Cardiology',
      departmentStyle: 'bg-brand-primary-soft text-primary',
      followUps: 142,
      efficiency: 94,
      avatar: 'https://ui-avatars.com/api/?name=Julianne+Moore&background=023629&color=fff',
    },
    {
      name: 'Dr. Marcus Thorne',
      email: 'M.thorne@followclaw.com',
      department: 'Neurology',
      departmentStyle: 'bg-blue-50 text-info',
      followUps: 128,
      efficiency: 88,
      avatar: 'https://ui-avatars.com/api/?name=Marcus+Thorne&background=2C5C7A&color=fff',
    },
    {
      name: 'Dr. Sarah Jenkins',
      email: 'S.jenkins@followclaw.com',
      department: 'Pediatrics',
      departmentStyle: 'bg-orange-50 text-secondary',
      followUps: 119,
      efficiency: 91,
      avatar: 'https://ui-avatars.com/api/?name=Sarah+Jenkins&background=9F4119&color=fff',
    },
  ]

  const handleLogout = () => {
    navigate('/login')
  }

  // Nav button class helpers
  const activeNavClass = 'flex items-center gap-3 px-4 py-3 bg-white text-emerald-900 shadow-sm border-r-4 border-emerald-800 transition-all duration-200 ease-in-out font-semibold w-full'
  const inactiveNavClass = 'flex items-center gap-3 px-4 py-3 text-emerald-800/60 hover:bg-white/50 transition-all duration-200 ease-in-out w-full'
  const bottomBtnClass = 'flex items-center gap-3 px-4 py-3 text-emerald-800/60 hover:bg-white/50 transition-all duration-200 w-full'

  return (
    <div className="font-body text-ink-primary antialiased">
      <div className="flex min-h-screen">
        {/* Sidebar */}
        <aside className="hidden md:flex flex-col h-screen sticky left-0 top-0 pt-6 pb-8 bg-emerald-50 w-64 border-r border-emerald-100 transition-all duration-200 ease-in-out font-sans text-sm tracking-tight z-50">
          {/* Brand */}
          <div className="px-6 mb-10 flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-primary flex items-center justify-center text-on-primary">
              <span className="material-symbols-outlined">medical_services</span>
            </div>
            <div>
              <h2 className="font-display-sm text-lg text-emerald-900 leading-tight">Operations</h2>
              <p className="text-[10px] uppercase tracking-widest text-emerald-800/60">Central Command</p>
            </div>
          </div>

          {/* Nav */}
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

          {/* Bottom links */}
          <div className="px-4 mt-auto pt-6 border-t border-emerald-100/50 space-y-1">
            <button type="button" className={bottomBtnClass}>
              <span className="material-symbols-outlined">help_center</span>
              <span>Support</span>
            </button>
            <button type="button" onClick={handleLogout} className={bottomBtnClass}>
              <span className="material-symbols-outlined">logout</span>
              <span>Logout</span>
            </button>
          </div>
        </aside>

        {/* Main */}
        <main className="flex-1 flex flex-col min-w-0">
          {/* Top nav bar */}
          <header className="flex justify-between items-center w-full px-8 py-3 sticky top-0 z-40 bg-emerald-50/50 backdrop-blur-md border-b border-emerald-100/20 shadow-sm transition-opacity">
            <div className="flex items-center gap-6">
              <h1 className="font-display-sm text-2xl font-bold text-emerald-900">FollowClaw</h1>
              <div className="relative hidden lg:block">
                <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-emerald-800/40">
                  search
                </span>
                <input
                  type="text"
                  placeholder="Search operations..."
                  className="bg-white/50 border-none rounded-full pl-10 pr-4 py-2 text-sm focus:ring-2 focus:ring-primary w-64 transition-all outline-none"
                />
              </div>
            </div>
            <div className="flex items-center gap-4">
              <button type="button" className="w-10 h-10 flex items-center justify-center rounded-full text-emerald-700/70 hover:bg-emerald-100/50 transition-colors">
                <span className="material-symbols-outlined">notifications</span>
              </button>
              <button type="button" className="w-10 h-10 flex items-center justify-center rounded-full text-emerald-700/70 hover:bg-emerald-100/50 transition-colors">
                <span className="material-symbols-outlined">settings</span>
              </button>
              <div className="h-8 w-[1px] bg-emerald-200/40 mx-1"></div>
              <div className="flex items-center gap-3 pl-2">
                <span className="font-display-sm italic text-lg text-emerald-900">Administrator</span>
                <img
                  alt="Administrator profile"
                  className="w-10 h-10 rounded-full object-cover ring-2 ring-emerald-100 shadow-sm"
                  src="https://ui-avatars.com/api/?name=Admin&background=1F4D3F&color=fff"
                />
              </div>
            </div>
          </header>

          {/* Page content */}
          <div className="p-8 lg:px-12 max-w-[1440px] mx-auto w-full space-y-8">
            {/* Title */}
            <div className="flex flex-col gap-1">
              <h2 className="font-display-sm text-display-sm text-primary">Overview</h2>
              <p className="text-ink-secondary text-body-sm font-medium tracking-wide">
                System performance and medical throughput dashboard.
              </p>
            </div>

            {/* KPI cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              {kpis.map((kpi, index) => {
                const baseClass = 'bg-white p-6 rounded-squircle shadow-[0_4px_20px_-4px_rgba(2,54,41,0.08)] border border-white flex flex-col gap-2'
                const cardClass = kpi.highlighted ? baseClass + ' bg-emerald-50/30' : baseClass
                return (
                  <div key={index} className={cardClass}>
                    <span className="text-label font-label text-ink-muted uppercase tracking-wider text-xs">
                      {kpi.label}
                    </span>
                    <div className="flex items-end gap-2">
                      <span className="font-stat text-stat text-primary leading-none">{kpi.value}</span>
                      <span className={'text-body-sm mb-1 ' + kpi.changeColor}>{kpi.change}</span>
                    </div>
                  </div>
                )
              })}
            </div>

            {/* Top Doctors Table */}
            <div className="bg-white rounded-squircle shadow-[0_4px_20px_-4px_rgba(2,54,41,0.08)] border border-white overflow-hidden">
              <div className="px-8 py-6 border-b border-surface-container flex justify-between items-center">
                <h3 className="font-h3 text-h3 text-primary">Top Doctors by Activity</h3>
                <button type="button" className="text-primary font-semibold text-body-sm flex items-center gap-1 hover:underline">
                  View full directory <span className="material-symbols-outlined text-sm">arrow_forward</span>
                </button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-surface-container-low">
                      <th className="px-8 py-4 text-label font-label text-ink-muted uppercase text-xs tracking-wider">Practitioner</th>
                      <th className="px-8 py-4 text-label font-label text-ink-muted uppercase text-xs tracking-wider">Department</th>
                      <th className="px-8 py-4 text-label font-label text-ink-muted uppercase text-xs tracking-wider">Follow-ups</th>
                      <th className="px-8 py-4 text-label font-label text-ink-muted uppercase text-xs tracking-wider">Efficiency</th>
                      <th className="px-8 py-4"></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-surface-container">
                    {doctors.map((doc, index) => (
                      <tr key={index} className="hover:bg-emerald-50/20 transition-colors">
                        <td className="px-8 py-5">
                          <div className="flex items-center gap-4">
                            <img alt={doc.name} src={doc.avatar} className="w-10 h-10 rounded-full object-cover" />
                            <div className="flex flex-col">
                              <span className="font-semibold text-primary">{doc.name}</span>
                              <span className="text-body-sm text-ink-muted">{doc.email}</span>
                            </div>
                          </div>
                        </td>
                        <td className="px-8 py-5">
                          <span className={'px-3 py-1 rounded-full text-body-sm font-medium ' + doc.departmentStyle}>
                            {doc.department}
                          </span>
                        </td>
                        <td className="px-8 py-5">
                          <span className="font-mono text-primary font-medium">{doc.followUps}</span>
                        </td>
                        <td className="px-8 py-5">
                          <div className="flex items-center gap-2">
                            <div className="w-24 h-2 bg-surface-container rounded-full overflow-hidden">
                              <div className="bg-risk-low h-full" style={{ width: doc.efficiency + '%' }}></div>
                            </div>
                            <span className="text-body-sm font-semibold text-risk-low">{doc.efficiency}%</span>
                          </div>
                        </td>
                        <td className="px-8 py-5 text-right">
                          <button type="button" className="p-2 hover:bg-surface-container rounded-full transition-colors text-ink-muted">
                            <span className="material-symbols-outlined">more_vert</span>
                          </button>
                        </td>
                      </tr>
                    ))}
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

export default AdminDashboard