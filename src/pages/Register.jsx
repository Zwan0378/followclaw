import { useState } from 'react'
import { Link } from 'react-router-dom'

function Register() {
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('doctor')
  const [password, setPassword] = useState('')
  const [agreeTerms, setAgreeTerms] = useState(false)

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!agreeTerms) {
      alert('Please agree to the terms first.')
      return
    }
    alert(`Account created!\nName: ${fullName}\nEmail: ${email}\nRole: ${role}`)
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
            <p className="font-body text-ink-secondary">Create your secure professional identity to begin.</p>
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
                Hospital/Facility Email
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

            {/* Role selection */}
            <div className="space-y-space-1">
              <label className="font-label text-label text-ink-muted uppercase tracking-wider">Professional Role</label>
              <div className="grid grid-cols-2 gap-space-3">
                <label className="cursor-pointer">
                  <input
                    type="radio"
                    name="role"
                    value="doctor"
                    checked={role === 'doctor'}
                    onChange={() => setRole('doctor')}
                    className="hidden"
                  />
                  <div className={`flex items-center justify-center gap-space-2 h-12 rounded-xl bg-surface-container-low border-2 transition-all ${
                    role === 'doctor' ? 'border-primary bg-brand-primary-soft' : 'border-transparent'
                  }`}>
                    <span className="material-symbols-outlined text-primary text-[20px]">medical_services</span>
                    <span className={`font-body text-body-sm font-medium ${role === 'doctor' ? 'text-primary' : 'text-ink-secondary'}`}>
                      Doctor
                    </span>
                  </div>
                </label>

                <label className="cursor-pointer">
                  <input
                    type="radio"
                    name="role"
                    value="admin"
                    checked={role === 'admin'}
                    onChange={() => setRole('admin')}
                    className="hidden"
                  />
                  <div className={`flex items-center justify-center gap-space-2 h-12 rounded-xl bg-surface-container-low border-2 transition-all ${
                    role === 'admin' ? 'border-primary bg-brand-primary-soft' : 'border-transparent'
                  }`}>
                    <span className="material-symbols-outlined text-primary text-[20px]">admin_panel_settings</span>
                    <span className={`font-body text-body-sm font-medium ${role === 'admin' ? 'text-primary' : 'text-ink-secondary'}`}>
                      Admin
                    </span>
                  </div>
                </label>
              </div>
            </div>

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
              <button
                type="submit"
                className="w-full h-12 bg-primary text-on-primary font-h3 text-h3 rounded-lg hover:bg-brand-primary-hover active:scale-[0.98] transition-all shadow-sm"
              >
                Create Account
              </button>
              <div className="flex items-start gap-space-2 px-space-1">
                <input
                  id="terms"
                  type="checkbox"
                  checked={agreeTerms}
                  onChange={(e) => setAgreeTerms(e.target.checked)}
                  className="mt-1 rounded border-border-strong text-primary focus:ring-primary"
                />
                <label className="font-body-sm text-ink-muted text-[12px] leading-snug" htmlFor="terms">
                  By creating an account, I agree to the{' '}
                  <a className="text-primary hover:underline underline-offset-2" href="#">Terms of Clinical Service</a>
                  {' '}and{' '}
                  <a className="text-primary hover:underline underline-offset-2" href="#">Data Protection Policy</a>.
                </label>
              </div>
            </div>
          </form>

          <div className="mt-space-8 pt-space-6 border-t border-border-subtle text-center">
            <p className="font-body text-body-sm text-ink-muted">
              Already part of the network?{' '}
              <Link to="/login" className="text-primary font-medium hover:underline underline-offset-4 ml-1">
                Log in here
              </Link>
            </p>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="w-full py-8 border-t border-stone-200">
        <div className="flex flex-col md:flex-row justify-between items-center px-6 max-w-7xl mx-auto gap-4">
          <span className="font-body-sm text-label text-stone-600">© 2024 FollowClaw Clinical. All rights reserved.</span>
          <div className="flex gap-space-4">
            <a className="font-body-sm text-label text-stone-500 hover:text-emerald-700" href="#">Privacy Policy</a>
            <a className="font-body-sm text-label text-stone-500 hover:text-emerald-700" href="#">Help Center</a>
          </div>
        </div>
      </footer>

      {/* Decorative background icon */}
      <div className="fixed bottom-0 right-0 p-space-10 opacity-10 pointer-events-none hidden lg:block">
        <span className="material-symbols-outlined text-[320px] text-primary select-none">stethoscope</span>
      </div>
    </div>
  )
}

export default Register