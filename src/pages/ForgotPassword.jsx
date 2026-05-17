import { useState } from 'react'
import { Link } from 'react-router-dom'
import { requestPasswordReset } from '../lib/api'

function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await requestPasswordReset(email)
      setSent(true)
    } catch (err) {
      setError(err.detail?.detail || err.message || 'Request failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-bg-canvas min-h-screen flex flex-col font-body text-ink-primary antialiased">
      <main className="flex-grow flex items-center justify-center px-space-4 py-space-12 relative overflow-hidden">
        {/* Decorative background */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full max-w-4xl h-full opacity-5 pointer-events-none">
          <div className="absolute top-[-10%] left-0 w-full h-full bg-surface-tint rounded-full blur-[120px]"></div>
        </div>

        {/* Card */}
        <div className="w-full max-w-[480px] z-10">
          <div className="bg-bg-surface squircle-xl shadow-[0_4px_24px_-1px_rgba(0,0,0,0.03)] border border-border-subtle p-space-6 md:p-space-8 transition-all duration-300">
            {/* Header */}
            <div className="text-center mb-space-8">
              <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-brand-primary-soft text-primary mb-space-5">
                <span className="material-symbols-outlined" style={{ fontVariationSettings: "'wght' 300" }}>
                  lock_reset
                </span>
              </div>
              <h1 className="font-display-sm text-display-sm text-primary mb-space-2 tracking-tight">Recover access</h1>
              <p className="font-body text-body text-ink-secondary max-w-[320px] mx-auto">
                Provide the email address associated with your FollowClaw account to receive reset instructions.
              </p>
            </div>

            {sent ? (
              <div className="text-center space-y-space-4">
                <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-risk-low-soft text-risk-low">
                  <span className="material-symbols-outlined">mark_email_read</span>
                </div>
                <p className="font-body text-ink-secondary">
                  If an account exists for <span className="font-medium text-ink-primary">{email}</span>, a reset link has been sent. Check your inbox.
                </p>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-space-6">
                <div className="space-y-space-2">
                  <label className="font-label text-label text-ink-muted block ml-1" htmlFor="email">
                    EMAIL ADDRESS
                  </label>
                  <div className="relative group">
                    <span className="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-ink-muted text-[20px] transition-colors group-focus-within:text-primary">
                      mail
                    </span>
                    <input
                      id="email"
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="name@clinical.followclaw.com"
                      required
                      className="w-full h-12 pl-12 pr-4 bg-surface-container-lowest border border-border-subtle rounded-[14px] font-body text-body focus:outline-none focus:ring-0 focus:border-primary transition-all placeholder:text-ink-muted/50"
                    />
                  </div>
                </div>

                {error && (
                  <p className="font-body-sm text-risk-high text-[13px] text-center">{error}</p>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full h-12 bg-primary text-on-primary rounded-[10px] font-h3 text-body-lg hover:bg-brand-primary-hover active:scale-[0.98] transition-all duration-200 shadow-sm flex items-center justify-center gap-2 disabled:opacity-60 disabled:cursor-not-allowed"
                >
                  {loading ? 'Sending…' : 'Send Reset Link'}
                </button>
              </form>
            )}

            {/* Back to login */}
            <div className="mt-space-8 pt-space-6 border-t border-border-subtle text-center">
              <Link to="/login" className="inline-flex items-center gap-2 font-body text-body-sm text-ink-secondary hover:text-primary transition-colors group">
                <span className="material-symbols-outlined text-[18px] transition-transform group-hover:-translate-x-1">
                  arrow_back
                </span>
                Back to login
              </Link>
            </div>
          </div>

          <p className="mt-space-6 text-center font-body-sm text-body-sm text-ink-muted">
            Need assistance?{' '}
            <a href="#" className="text-primary hover:underline decoration-brand-primary-soft underline-offset-4">
              Clinical Support
            </a>
          </p>
        </div>
      </main>

      {/* Footer */}
      <footer className="w-full py-8 bg-stone-50 border-t border-stone-200">
        <div className="flex flex-col md:flex-row justify-between items-center px-6 max-w-7xl mx-auto gap-4">
          <div className="font-sans text-xs tracking-wide text-stone-600">
            © 2024 FollowClaw Clinical. All rights reserved.
          </div>
          <nav className="flex gap-6">
            <a href="#" className="font-sans text-xs tracking-wide text-stone-500 hover:underline">Privacy Policy</a>
            <a href="#" className="font-sans text-xs tracking-wide text-stone-500 hover:underline">Terms of Service</a>
            <a href="#" className="font-sans text-xs tracking-wide text-stone-500 hover:underline">Help Center</a>
          </nav>
        </div>
      </footer>
    </div>
  )
}

export default ForgotPassword