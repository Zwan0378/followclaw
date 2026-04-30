import { Link, useNavigate, useLocation } from 'react-router-dom'

function Sidebar({ userName, userRole, userAvatar, role = 'doctor' }) {
  const navigate = useNavigate()
  const location = useLocation()

  // Determine which nav item is active based on current URL
  const isActive = (path) => location.pathname === path

  // Navigation items differ based on user role
  const dashboardPath = role === 'admin' ? '/admin-dashboard' : '/doctor-dashboard'
  const navItems = [
    { path: dashboardPath, label: 'Dashboard', icon: 'dashboard' },
    { path: '/patients', label: 'Patient Database', icon: 'group' },
  ]

  const handleLogout = () => {
    navigate('/login')
  }

  // Generate fallback avatar if not provided
  const fallbackAvatar = 'https://ui-avatars.com/api/?name=' + encodeURIComponent(userName) + '&background=1F4D3F&color=fff'
  const avatar = userAvatar || fallbackAvatar

  // Style classes for active vs inactive nav items
  const activeNavClass = 'flex items-center gap-3 px-4 py-3 rounded-lg transition-colors duration-200 text-[#1F4D3F] font-bold border-r-4 border-[#1F4D3F] bg-white/50'
  const inactiveNavClass = 'flex items-center gap-3 px-4 py-3 rounded-lg transition-colors duration-200 text-slate-500 hover:text-[#1F4D3F] hover:bg-white/40'

  return (
    <aside className="h-screen w-72 border-r border-slate-200 bg-[#F7F6F2] flex flex-col py-8 px-4 flex-shrink-0 sticky top-0">
      {/* Brand */}
      <div className="mb-10 px-4">
        <span className="text-2xl font-bold text-[#1F4D3F] font-['Fraunces']">FollowClaw</span>
      </div>

      {/* User profile */}
      <div className="flex items-center gap-3 px-4 mb-10">
        <img
          alt="User profile"
          className="w-12 h-12 rounded-full object-cover bg-surface-container"
          src={avatar}
        />
        <div>
          <p className="font-['Fraunces'] font-semibold text-lg tracking-tight text-[#1F4D3F]">{userName}</p>
          <p className="text-body-sm text-ink-muted">{userRole}</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1">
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

      {/* Bottom actions */}
      <div className="mt-auto space-y-1">
        <a
          href="#"
          className="flex items-center gap-3 px-4 py-3 rounded-lg text-slate-500 hover:text-[#1F4D3F] hover:bg-white/40 transition-colors duration-200"
        >
          <span className="material-symbols-outlined">settings</span>
          <span>Settings</span>
        </a>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-4 py-3 rounded-lg text-slate-500 hover:text-[#1F4D3F] hover:bg-white/40 transition-colors duration-200"
        >
          <span className="material-symbols-outlined">logout</span>
          <span>Log out</span>
        </button>
      </div>
    </aside>
  )
}

export default Sidebar