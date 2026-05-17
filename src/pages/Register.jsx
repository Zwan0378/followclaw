import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { register } from '../lib/api'

function parseRoles(code) {
  const trimmed = (code || '').trim().toUpperCase()
  // Match "FC-" then a 2-letter role prefix
  const match = trimmed.match(/^FC-(DR|AD|DA)/)
  if (!match) return { doctor: false, admin: false, valid: false }
  const prefix = match[1]
  return {
    doctor: prefix === 'DR' || prefix === 'DA',
    admin:  prefix === 'AD' || prefix === 'DA',
    valid:  true,
  }
}

function Register() {
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [inviteCode, setInviteCode] = useState('')
  const [password, setPassword] = useState('')
  const [agreeTerms, setAgreeTerms] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // Roles are inferred from the invitation code, not picked by the user.
  // The recipient sees their role grants light up as they type the code,
  // so they always know what they're about to register as.
  const roles = parseRoles(inviteCode)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!agreeTerms) { setError('Please agree to the terms first.'); return }
    if (!inviteCode.trim()) { setError('Registration requires an invitation code from your clinic admin.'); return }
    setLoading(true)
    try {
      await register(fullName, email, password, inviteCode)
      navigate('/login', { state: { registered: true } })
    } catch (err) {
      setError(err.detail?.detail || err.message || 'Registration failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-bg-canvas text-ink-primary font-body antialiased min-h-screen flex flex-col">
      {/* Header */}
      <header className="fixed top-0 w-full z-50 h-16 px-6 md:px-12 flex items-center justify-center">
        <div className="font-display-lg text-h1 tracking-tight text-primary">FollowClaw</div>
      </header>

      {/* Main */}
      <main className="flex-grow flex items-center justify-center px-6 py-20">
        <div className="w-full max-w-[560px] bg-bg-surface shadow-lg rounded-xl overflow-hidden border border-border-subtle p-space-6 md:p-space-8">
          <div className="text-center mb-space-8">
            <h1 className="font-display-sm text-display-sm text-primary mb-space-2">Join the Clinical Network</h1>
            <p className="font-body text-ink-secondary">Enter the invitation code your clinic admin gave you.</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-space-5">
            {/* Full Name */}
            <div className="space-y-space-1">
              <label className="font-label text-label text-ink-muted uppercase tracking-wider" htmlFor="full_name">
                Full Name
              </label>
              <input
                id="full_name"
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Dr. Julian Thorne"
                className="w-full h-12 px-space-4 bg-surface-container-low border-none rounded-xl focus:ring-2 focus:ring-primary/20 transition-all font-body text-body outline-none placeholder:text-ink-muted/50"
              />
            </div>

            {/* Email */}
            <div className="space-y-space-1">
              <label className="font-label text-label text-ink-muted uppercase tracking-wider" htmlFor="email">
                Professional Email
              </label>
              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="j.thorne@st-jude.medical"
                className="w-full h-12 px-space-4 bg-surface-container-low border-none rounded-xl focus:ring-2 focus:ring-primary/20 transition-all font-body text-body outline-none placeholder:text-ink-muted/50"
              />
            </div>

            {/* Invitation code — this is the source of truth for roles */}
            <div className="space-y-space-1">
              <div className="flex justify-between items-center">
                <label className="font-label text-label text-ink-muted uppercase tracking-wider" htmlFor="invite_code">
                  Invitation Code
                </label>
                <span className="font-body-sm text-ink-muted text-[11px]">Required</span>
              </div>
              <input
                id="invite_code"
                type="text"
                value={inviteCode}
                onChange={(e) => setInviteCode(e.target.value)}
                placeholder="FC-XX-XXXX-XXXX"
                className="w-full h-12 px-space-4 bg-surface-container-low border-none rounded-xl focus:ring-2 focus:ring-primary/20 transition-all font-body text-body outline-none placeholder:text-ink-muted/50 tracking-wider"
              />
              <p className="font-body-sm text-ink-muted text-[12px] pt-space-1">
                Your access level is determined by this code. Contact your clinic admin if you don't have one.
              </p>
            </div>

            {/* Roles preview — appears once the prefix is recognisable */}
            {roles.valid && (
              <div className="space-y-space-2">
                <label className="font-label text-label text-ink-muted uppercase tracking-wider">
                  This Code Grants
                </label>
                <div className={`grid gap-space-3 ${roles.doctor && roles.admin ? 'grid-cols-2' : 'grid-cols-1'}`}>
                  {roles.doctor && (
                    <div className="flex items-center justify-center gap-space-2 h-12 rounded-xl bg-brand-primary-soft border-2 border-primary">
                      <span className="material-symbols-outlined text-primary text-[20px]">medical_services</span>
                      <span className="font-body text-body-sm font-medium text-primary">
                        Doctor
                      </span>
                      <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                    </div>
                  )}
                  {roles.admin && (
                    <div className="flex items-center justify-center gap-space-2 h-12 rounded-xl bg-brand-primary-soft border-2 border-primary">
                      <span className="material-symbols-outlined text-primary text-[20px]">admin_panel_settings</span>
                      <span className="font-body text-body-sm font-medium text-primary">
                        Admin
                      </span>
                      <span className="material-symbols-outlined text-primary text-[18px]">check_circle</span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Password */}
            <div className="space-y-space-1">
              <div className="flex justify-between items-center">
                <label className="font-label text-label text-ink-muted uppercase tracking-wider" htmlFor="password">
                  Password
                </label>
                <span className="font-body-sm text-ink-muted text-[11px]">Min. 12 characters</span>
              </div>
              <input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full h-12 px-space-4 bg-surface-container-low border-none rounded-xl focus:ring-2 focus:ring-primary/20 transition-all font-body text-body outline-none placeholder:text-ink-muted/50"
              />
            </div>

            {/* CTA */}
            <div className="pt-space-4 space-y-space-4">
              {error && (
                <p className="font-body-sm text-risk-high text-[13px] text-center">{error}</p>
              )}
              <button
                type="submit"
                disabled={loading}
                className="w-full h-12 bg-primary text-white rounded-xl font-body text-body font-medium hover:bg-primary/90 transition-all disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {loading ? 'Creating Account…' : 'Create Account'}
              </button>

              <label className="flex items-start gap-space-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={agreeTerms}
                  onChange={(e) => setAgreeTerms(e.target.checked)}
                  className="mt-1 accent-primary"
                />
                <span className="font-body-sm text-ink-secondary text-[13px]">
                  I agree to the FollowClaw Clinical Network Terms of Service and Privacy Policy.
                </span>
              </label>

              <p className="font-body-sm text-ink-secondary text-center text-[13px]">
                Already have an account?{' '}
                <Link to="/login" className="text-primary font-medium hover:underline">
                  Sign in
                </Link>
              </p>
            </div>
          </form>
        </div>
      </main>
    </div>
  )
}

export default Register