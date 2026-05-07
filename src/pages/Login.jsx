import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { login } from '../lib/api'

function Login() {
  const navigate = useNavigate()

  // State management
  const [selectedRole, setSelectedRole] = useState('doctor')
  const [showPassword, setShowPassword] = useState(false)
  const [email, setEmail]       = useState('admin@followclaw.demo')   // pre-filled demo creds
  const [password, setPassword] = useState('Admin1234')
  const [remember, setRemember] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError]           = useState('')

  // Real submit handler — calls backend, stores JWT, then navigates
  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const data = await login(email, password)
      // The backend returns the role on `data.user.role` — we trust it
      // over the user's role-card click to ensure server-side role
      // gating actually maps to the same dashboard.
      const role = data?.user?.role
      if (role === 'doctor' || role === 'clinic_admin') {
        navigate(role === 'doctor' ? '/doctor-dashboard' : '/admin-dashboard')
      } else {
        // Fallback to user's selected role if backend gave something unexpected
        navigate(selectedRole === 'doctor' ? '/doctor-dashboard' : '/admin-dashboard')
      }
    } catch (err) {
      setError(err.detail?.detail || err.message || 'Sign-in failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="bg-bg-canvas h-screen overflow-hidden flex flex-col font-body text-ink-primary selection:bg-primary-fixed">
      {/* Header */}
      <header className="w-full pt-space-6 pb-space-3 flex justify-center">
        <h1 className="font-display-sm text-[24px] text-primary tracking-tight">FollowClaw</h1>
      </header>

      {/* Main */}
      <main className="flex-grow flex items-center justify-center px-space-4 py-space-4">
        <div className="max-w-[620px] w-full flex flex-col items-center text-center">
          <div className="mb-space-6">
            <h2 className="font-display-sm text-[32px] text-ink-primary mb-1">Welcome to FollowClaw</h2>
            <p className="font-body-lg text-ink-secondary">Choose your role to sign in</p>
          </div>

          {/* Role selection */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-4 w-full mb-space-8">
            {/* Doctor */}
            <button
              type="button"
              onClick={() => setSelectedRole('doctor')}
              className={`group relative flex flex-row items-center text-left p-space-4 bg-surface-container-lowest border-2 rounded-xl transition-all duration-300 ${
                selectedRole === 'doctor'
                  ? 'border-primary role-card-selected'
                  : 'border-transparent hover:border-border-strong role-card-shadow hover:-translate-y-0.5'
              }`}
            >
              <div className={`mr-4 p-2 rounded-lg shrink-0 transition-colors ${
                selectedRole === 'doctor'
                  ? 'bg-brand-primary-soft text-primary'
                  : 'bg-surface-container-low text-ink-secondary group-hover:bg-brand-primary-soft group-hover:text-primary'
              }`}>
                <span className="material-symbols-outlined text-[24px]">medical_services</span>
              </div>
              <div className="flex-grow">
                <h3 className="font-h3 text-[16px] text-ink-primary leading-tight">Doctor</h3>
                <p className="font-body-sm text-[12px] text-ink-muted leading-tight">Clinical dashboard</p>
              </div>
              {selectedRole === 'doctor' && (
                <div className="ml-2">
                  <span
                    className="material-symbols-outlined text-primary text-[20px]"
                    style={{ fontVariationSettings: '"FILL" 1' }}
                  >
                    check_circle
                  </span>
                </div>
              )}
            </button>

            {/* Admin */}
            <button
              type="button"
              onClick={() => setSelectedRole('admin')}
              className={`group relative flex flex-row items-center text-left p-space-4 bg-surface-container-lowest border-2 rounded-xl transition-all duration-300 ${
                selectedRole === 'admin'
                  ? 'border-primary role-card-selected'
                  : 'border-transparent hover:border-border-strong role-card-shadow hover:-translate-y-0.5'
              }`}
            >
              <div className={`mr-4 p-2 rounded-lg shrink-0 transition-colors ${
                selectedRole === 'admin'
                  ? 'bg-brand-primary-soft text-primary'
                  : 'bg-surface-container-low text-ink-secondary group-hover:bg-brand-primary-soft group-hover:text-primary'
              }`}>
                <span className="material-symbols-outlined text-[24px]">settings_account_box</span>
              </div>
              <div className="flex-grow">
                <h3 className="font-h3 text-[16px] text-ink-primary leading-tight">Admin</h3>
                <p className="font-body-sm text-[12px] text-ink-muted leading-tight">Manage settings</p>
              </div>
              {selectedRole === 'admin' && (
                <div className="ml-2">
                  <span
                    className="material-symbols-outlined text-primary text-[20px]"
                    style={{ fontVariationSettings: '"FILL" 1' }}
                  >
                    check_circle
                  </span>
                </div>
              )}
            </button>
          </div>

          {/* Sign-in form */}
          <div className="w-full max-w-[420px] bg-surface-container-lowest rounded-xl p-space-6 role-card-shadow border border-border-subtle">
            <div className="text-left mb-space-4">
              <h4 className="font-h3 text-[18px] text-ink-primary">Sign in</h4>
              <p className="font-body-sm text-ink-muted">Enter credentials for your portal</p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-space-3 text-left">
              {/* Email */}
              <div>
                <label className="block font-label text-label text-ink-secondary uppercase mb-1" htmlFor="email">
                  Email or Username
                </label>
                <input
                  id="email"
                  type="text"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="dr.smith@facility.com"
                  className="w-full h-[40px] px-3 rounded-lg border border-outline-variant focus:border-primary focus:ring-1 focus:ring-primary outline-none text-body-sm transition-all"
                />
              </div>

              {/* Password */}
              <div className="relative">
                <div className="flex justify-between items-center mb-1">
                  <label className="font-label text-label text-ink-secondary uppercase" htmlFor="password">
                    Password
                  </label>
                  <Link
                    to="/forgot-password"
                    className="font-label text-label text-primary font-semibold hover:underline"
                  >
                    Forgot password?
                  </Link>
                </div>
                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full h-[40px] pl-3 pr-10 rounded-lg border border-outline-variant focus:border-primary focus:ring-1 focus:ring-primary outline-none text-body-sm transition-all"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-ink-muted hover:text-primary transition-colors"
                  >
                    <span className="material-symbols-outlined text-[18px]">
                      {showPassword ? 'visibility_off' : 'visibility'}
                    </span>
                  </button>
                </div>
              </div>

              {/* Remember me */}
              <div className="flex items-center gap-space-2 py-1">
                <input
                  id="remember"
                  type="checkbox"
                  checked={remember}
                  onChange={(e) => setRemember(e.target.checked)}
                  className="w-4 h-4 rounded border-outline-variant text-primary focus:ring-primary"
                />
                <label className="font-body-sm text-ink-secondary cursor-pointer" htmlFor="remember">
                  Remember me
                </label>
              </div>

              {/* Error banner */}
              {error && (
                <div className="text-body-sm text-risk-high bg-risk-high-soft px-3 py-2 rounded-lg">
                  {error}
                </div>
              )}

              {/* Submit button */}
              <button
                type="submit"
                disabled={submitting}
                className="w-full h-[42px] bg-primary text-on-primary font-h3 text-[15px] rounded-button hover:bg-brand-primary-hover transition-all shadow-md active:scale-[0.98] mt-1 disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {submitting ? 'Signing in…' : 'Sign in'}
              </button>
            </form>

            <div className="mt-space-4 pt-space-4 border-t border-border-subtle">
              <p className="font-body-sm text-ink-muted text-center">
                New to FollowClaw?{' '}
                <Link
                  to="/register"
                  className="text-primary font-semibold hover:underline transition-colors"
                >
                  Register
                </Link>
              </p>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="w-full py-space-4 px-space-6 border-t border-border-subtle flex flex-row justify-between items-center bg-bg-canvas">
        <div className="flex gap-space-4">
          <a className="font-label text-label text-ink-muted hover:text-primary transition-colors" href="#">Privacy Policy</a>
          <a className="font-label text-label text-ink-muted hover:text-primary transition-colors" href="#">Terms</a>
          <a className="font-label text-label text-ink-muted hover:text-primary transition-colors" href="#">Security</a>
        </div>
        <p className="font-label text-label text-ink-muted">© 2024 FollowClaw. All rights reserved.</p>
      </footer>
    </div>
  )
}

export default Login
