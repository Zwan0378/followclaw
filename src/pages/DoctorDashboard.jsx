import Sidebar from '../components/Sidebar.jsx'

function DoctorDashboard() {
  // KPI metrics displayed at the top of the dashboard
  const kpis = [
    {
      label: 'Urgent Alerts',
      value: '04',
      valueColor: 'text-risk-high',
      borderColor: 'border-risk-high',
      trendIcon: 'trending_up',
      trendText: '20% from yesterday',
      trendColor: 'text-risk-high',
    },
    {
      label: 'Patients in Follow-up',
      value: '128',
      valueColor: 'text-primary',
      borderColor: 'border-primary',
      trendIcon: 'remove',
      trendText: 'Steady vs. last week',
      trendColor: 'text-primary',
    },
    {
      label: 'Avg Response Time',
      value: '14',
      unit: 'min',
      valueColor: 'text-on-surface',
      borderColor: 'border-risk-medium',
      trendIcon: 'trending_down',
      trendText: '-2 min improvement',
      trendColor: 'text-risk-low',
    },
  ]

  // Patient alerts that require attention
  const alerts = [
    {
      id: 'FLW-8902',
      name: 'Eleanor Vance',
      condition: 'Cardiac Post-op',
      avatar: 'https://ui-avatars.com/api/?name=Eleanor+Vance&background=A8362A&color=fff',
      alertTitle: 'High HR Alert',
      alertDetail: '118 bpm • 2 mins ago',
      severity: 'high',
      severityLabel: 'URGENT',
    },
    {
      id: 'FLW-4431',
      name: 'Marcus Aurelius',
      condition: 'Hypertension',
      avatar: 'https://ui-avatars.com/api/?name=Marcus+Aurelius&background=B8861A&color=fff',
      alertTitle: 'Missed Medication',
      alertDetail: 'Dose: Lisinopril • 4h overdue',
      severity: 'medium',
      severityLabel: 'MEDIUM',
    },
    {
      id: 'FLW-7710',
      name: 'Sasha Blane',
      condition: 'Post-Partum',
      avatar: 'https://ui-avatars.com/api/?name=Sasha+Blane&background=A8362A&color=fff',
      alertTitle: 'SpO2 Drop',
      alertDetail: '89% saturation • 12 mins ago',
      severity: 'high',
      severityLabel: 'URGENT',
    },
  ]

  // Color mappings for different severity levels
  const severityStyles = {
    high: {
      bar: 'bg-risk-high',
      text: 'text-risk-high',
      pill: 'bg-risk-high-soft text-risk-high',
      dot: 'bg-risk-high',
    },
    medium: {
      bar: 'bg-risk-medium',
      text: 'text-risk-medium',
      pill: 'bg-risk-medium-soft text-risk-medium',
      dot: 'bg-risk-medium',
    },
  }

  // Risk distribution breakdown for the donut chart
  const riskProfile = [
    { label: 'Stable (60%)', count: 76, color: 'bg-risk-low' },
    { label: 'Monitor (25%)', count: 32, color: 'bg-risk-medium' },
    { label: 'Critical (15%)', count: 20, color: 'bg-risk-high' },
  ]

  return (
    <div className="bg-bg-canvas font-body text-on-background min-h-screen flex">
      <Sidebar
        userName="Dr. Aris Thorne"
        userRole="Chief Medical Officer"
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
        </header>

        {/* Main content area */}
        <div className="p-8 max-w-[1440px] mx-auto">
          {/* Greeting header */}
          <div className="mb-10">
            <h1 className="font-display-sm text-display-sm text-ink-primary mb-1">
              Good morning, Dr. Thorne
            </h1>
            <p className="font-body text-body-lg text-ink-muted">
              You have 4 urgent review requests and 12 routine follow-ups scheduled for today.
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
                    {kpi.unit && <span className="font-display-sm text-h2 text-ink-muted">{kpi.unit}</span>}
                  </div>
                </div>
                <div className={`flex items-center gap-2 mt-4 text-body-sm ${kpi.trendColor} font-medium`}>
                  <span className="material-symbols-outlined">{kpi.trendIcon}</span>
                  <span>{kpi.trendText}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Two-column layout: Alerts + Risk Profile */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-6">
            {/* Left column */}
            <div className="lg:col-span-8 space-y-space-6">
              {/* Needs Attention list */}
              <section className="bg-bg-surface rounded-squircle shadow-sm overflow-hidden">
                <div className="px-space-5 py-space-4 border-b border-surface-container flex justify-between items-center">
                  <h3 className="font-h3 text-h3 text-ink-primary">Needs Attention</h3>
                  <button className="text-body-sm text-primary font-medium hover:underline">
                    View All
                  </button>
                </div>
                <div className="divide-y divide-surface-container">
                  {alerts.map((alert) => {
                    const style = severityStyles[alert.severity]
                    return (
                      <div
                        key={alert.id}
                        className="p-space-5 flex items-center justify-between hover:bg-surface-bright transition-colors"
                      >
                        <div className="flex items-center gap-space-4">
                          <div className={`w-1 ${style.bar} h-12 rounded-full`}></div>
                          <img
                            alt={alert.name}
                            src={alert.avatar}
                            className="w-12 h-12 rounded-full object-cover"
                          />
                          <div>
                            <p className="font-body-lg font-semibold text-ink-primary">{alert.name}</p>
                            <p className="text-body-sm text-ink-muted">
                              ID: #{alert.id} • {alert.condition}
                            </p>
                          </div>
                        </div>
                        <div className="flex items-center gap-space-6">
                          <div className="text-right">
                            <p className={`text-body-sm font-medium ${style.text}`}>{alert.alertTitle}</p>
                            <p className="text-body-sm text-ink-muted">{alert.alertDetail}</p>
                          </div>
                          <div className={`px-3 py-1 ${style.pill} rounded-full text-label flex items-center gap-1`}>
                            <div className={`w-1.5 h-1.5 rounded-full ${style.dot}`}></div>
                            {alert.severityLabel}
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

              {/* Shift Progress */}
              <section className="bg-bg-sunken p-space-5 rounded-squircle border border-border-subtle">
                <div className="flex items-center gap-3 mb-4">
                  <span className="material-symbols-outlined text-primary">event_note</span>
                  <h3 className="font-h3 text-h3 text-ink-primary">Shift Progress</h3>
                </div>
                <div className="space-y-4">
                  <div>
                    <div className="flex justify-between text-label text-ink-muted mb-2">
                      <span>CONSULTATIONS</span>
                      <span>8 / 12</span>
                    </div>
                    <div className="h-2 w-full bg-white rounded-full overflow-hidden">
                      <div className="h-full bg-primary" style={{ width: '66%' }}></div>
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-label text-ink-muted mb-2">
                      <span>REPORTS SIGNED</span>
                      <span>4 / 15</span>
                    </div>
                    <div className="h-2 w-full bg-white rounded-full overflow-hidden">
                      <div className="h-full bg-primary" style={{ width: '26%' }}></div>
                    </div>
                  </div>
                </div>
              </section>
            </div>

            {/* Right column: Risk Profile */}
            <div className="lg:col-span-4 space-y-space-6">
              <section className="bg-bg-surface p-space-5 rounded-squircle shadow-sm border border-slate-200">
                <h3 className="font-h3 text-h3 text-ink-primary mb-6">Patient Risk Profile</h3>
                <div className="flex flex-col items-center justify-center py-4">
                  <div className="relative w-40 h-40 flex items-center justify-center">
                    {/* Donut chart SVG */}
                    <svg className="w-full h-full -rotate-90" viewBox="0 0 36 36">
                      <circle cx="18" cy="18" fill="transparent" r="15.915" stroke="#E5F1E9" strokeWidth="3" />
                      <circle cx="18" cy="18" fill="transparent" r="15.915" stroke="#2F7D4E" strokeDasharray="60 40" strokeDashoffset="0" strokeWidth="3" />
                      <circle cx="18" cy="18" fill="transparent" r="15.915" stroke="#B8861A" strokeDasharray="25 75" strokeDashoffset="-60" strokeWidth="3" />
                      <circle cx="18" cy="18" fill="transparent" r="15.915" stroke="#A8362A" strokeDasharray="15 85" strokeDashoffset="-85" strokeWidth="3" />
                    </svg>
                    <div className="absolute flex flex-col items-center">
                      <span className="font-display-sm text-h1 text-ink-primary">128</span>
                      <span className="text-label text-ink-muted">Total</span>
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
            </div>
          </div>
        </div>
      </main>

      {/* Floating action button */}
      <button className="fixed bottom-8 right-8 bg-primary text-on-primary w-16 h-16 rounded-full shadow-lg hover:scale-105 transition-all flex items-center justify-center z-50">
        <span className="material-symbols-outlined text-3xl">medical_services</span>
      </button>
    </div>
  )
}

export default DoctorDashboard