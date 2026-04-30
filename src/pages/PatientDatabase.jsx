import Sidebar from '../components/Sidebar.jsx'

function PatientDatabase() {
  // KPI summary cards at the top
  const summaryStats = [
    { label: 'Total Population', value: '1,284', valueColor: 'text-primary', badge: '↑ 12%', badgeStyle: 'text-risk-low text-xs font-bold font-mono' },
    { label: 'High Risk Cases', value: '42', valueColor: 'text-risk-high', badge: 'ACT NOW', badgeStyle: 'bg-risk-high-soft text-risk-high px-1.5 py-0.5 rounded text-[10px] font-bold font-mono' },
    { label: 'Observation', value: '156', valueColor: 'text-risk-medium', badge: 'STABLE', badgeStyle: 'text-ink-muted text-xs font-mono' },
    { label: 'Avg Contact Interval', value: '2.4d', valueColor: 'text-info', badge: 'verified', badgeStyle: 'icon' },
  ]

  // Patient records
  const patients = [
    {
      id: 'FC-49201-9',
      name: 'Elias Janssen',
      initials: 'EJ',
      avatar: null,
      risk: 'high',
      riskLabel: 'High Risk',
      program: 'Post-Operative Recovery',
      programDetail: 'Cardiac Unit V',
      lastContact: '14 mins ago',
      contactType: 'Telehealth Sync',
    },
    {
      id: 'FC-33812-4',
      name: 'Sarah McAllister',
      initials: 'SM',
      avatar: 'https://ui-avatars.com/api/?name=Sarah+McAllister&background=B8861A&color=fff',
      risk: 'medium',
      riskLabel: 'Observation',
      program: 'Chronic Hypertension',
      programDetail: 'Wellness Group B',
      lastContact: '4 hours ago',
      contactType: 'Manual Log',
    },
    {
      id: 'FC-21008-2',
      name: 'Benjamin Thorne',
      initials: 'BT',
      avatar: null,
      risk: 'low',
      riskLabel: 'Low Risk',
      program: 'General Health Monitoring',
      programDetail: 'Primary Care',
      lastContact: 'Yesterday',
      contactType: 'Routine Check-in',
    },
    {
      id: 'FC-55190-0',
      name: 'David Chen',
      initials: 'DC',
      avatar: 'https://ui-avatars.com/api/?name=David+Chen&background=2F7D4E&color=fff',
      risk: 'low',
      riskLabel: 'Low Risk',
      program: 'Physiotherapy Support',
      programDetail: 'Orthopedics',
      lastContact: '2 days ago',
      contactType: 'Sensor Update',
    },
  ]

  // Risk style mappings
  const riskStyles = {
    high: { bar: 'bg-risk-high', pill: 'bg-risk-high-soft text-risk-high', dot: 'bg-risk-high' },
    medium: { bar: 'bg-risk-medium', pill: 'bg-risk-medium-soft text-risk-medium', dot: 'bg-risk-medium' },
    low: { bar: 'bg-risk-low', pill: 'bg-risk-low-soft text-risk-low', dot: 'bg-risk-low' },
  }

  // Pagination buttons
  const paginationBtnBase = 'w-8 h-8 flex items-center justify-center rounded border text-xs transition-all'
  const paginationActive = paginationBtnBase + ' border-primary bg-primary text-on-primary font-bold'
  const paginationInactive = paginationBtnBase + ' border-border-strong bg-surface text-ink-primary hover:bg-surface-container-high'
  const paginationDisabled = paginationBtnBase + ' border-border-strong bg-surface text-ink-muted opacity-30 cursor-not-allowed'

  return (
    <div className="bg-bg-canvas font-body text-on-background flex h-screen overflow-hidden">
      <Sidebar
        userName="Dr. Aris Thorne"
        userRole="Lead Clinician"
        role="doctor"
      />

      {/* Main */}
      <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top app bar */}
        <header className="flex justify-between items-center px-8 w-full h-16 sticky top-0 z-40 bg-[#FAF9F6]/80 backdrop-blur-md border-b border-slate-200">
          <div className="flex items-center gap-8 flex-1">
            <div className="relative w-full max-w-md">
              <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-lg">
                search
              </span>
              <input
                type="text"
                placeholder="Search patients, conditions, or IDs..."
                className="w-full bg-surface-container-low rounded-input pl-10 pr-4 py-2 border-transparent focus:border-primary focus:ring-1 focus:ring-primary text-body-sm outline-none transition-all"
              />
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button type="button" className="p-2 text-slate-600 hover:text-primary hover:bg-white/50 rounded-full transition-all relative">
              <span className="material-symbols-outlined">notifications</span>
              <span className="absolute top-2 right-2 w-2 h-2 bg-risk-high rounded-full border-2 border-white"></span>
            </button>
          </div>
        </header>

        {/* Database canvas */}
        <div className="flex-1 overflow-y-auto p-8 max-w-[1440px] mx-auto w-full">
          {/* Header with title + actions */}
          <div className="flex items-baseline justify-between mb-8">
            <div>
              <h1 className="font-h1 text-h1 text-ink-primary">Patient Database</h1>
              <p className="font-body text-ink-muted mt-1">Manage active clinical oversight for 1,284 patients</p>
            </div>
            <div className="flex items-center gap-3">
              <button type="button" className="flex items-center gap-2 rounded-button border border-border-strong px-4 py-2 text-sm font-medium text-ink-secondary bg-surface hover:bg-surface-container-low transition-all">
                <span className="material-symbols-outlined text-base">filter_list</span>
                Filter
              </button>
              <button type="button" className="flex items-center gap-2 rounded-button border border-border-strong px-4 py-2 text-sm font-medium text-ink-secondary bg-surface hover:bg-surface-container-low transition-all">
                <span className="material-symbols-outlined text-base">download</span>
                Export CSV
              </button>
            </div>
          </div>

          {/* KPI cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-10">
            {summaryStats.map((stat, index) => (
              <div key={index} className="rounded-card bg-surface border border-border-subtle p-5 shadow-[0_2px_4px_rgba(0,0,0,0.02)]">
                <p className="font-label text-ink-muted uppercase mb-1">{stat.label}</p>
                <div className="flex items-baseline gap-2">
                  <span className={'font-stat text-stat ' + stat.valueColor}>{stat.value}</span>
                  {stat.badgeStyle === 'icon' ? (
                    <span className="material-symbols-outlined text-info text-sm">{stat.badge}</span>
                  ) : (
                    <span className={stat.badgeStyle}>{stat.badge}</span>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Patient table */}
          <div className="bg-surface border border-border-subtle rounded-card overflow-hidden shadow-sm">
            {/* Table header */}
            <div className="grid grid-cols-12 gap-4 px-6 py-4 bg-surface-container-low border-b border-border-subtle">
              <div className="col-span-4 font-label text-ink-muted uppercase">Patient Name &amp; ID</div>
              <div className="col-span-2 font-label text-ink-muted uppercase text-center">Risk Status</div>
              <div className="col-span-3 font-label text-ink-muted uppercase">Clinical Program</div>
              <div className="col-span-2 font-label text-ink-muted uppercase">Last Contact</div>
              <div className="col-span-1 font-label text-ink-muted uppercase text-right">Action</div>
            </div>

            {/* Patient rows */}
            <div className="divide-y divide-border-subtle">
              {patients.map((patient) => {
                const style = riskStyles[patient.risk]
                return (
                  <div
                    key={patient.id}
                    className="grid grid-cols-12 gap-4 px-6 py-5 items-center hover:bg-surface-container-low/50 transition-all cursor-pointer relative"
                  >
                    {/* Risk severity bar (left edge) */}
                    <div className={'absolute left-0 top-2 bottom-2 w-1 rounded-r-full ' + style.bar}></div>

                    {/* Name + ID */}
                    <div className="col-span-4 flex items-center gap-4">
                      <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center shrink-0 overflow-hidden">
                        {patient.avatar ? (
                          <img alt={patient.name} src={patient.avatar} className="w-full h-full object-cover" />
                        ) : (
                          <span className="font-mono text-xs font-bold text-slate-400">{patient.initials}</span>
                        )}
                      </div>
                      <div>
                        <p className="font-h3 text-h3 text-ink-primary">{patient.name}</p>
                        <p className="font-mono text-xs text-ink-muted">{patient.id}</p>
                      </div>
                    </div>

                    {/* Risk pill */}
                    <div className="col-span-2 flex justify-center">
                      <span className={'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-bold uppercase tracking-wider ' + style.pill}>
                        <span className={'w-1.5 h-1.5 rounded-full ' + style.dot}></span>
                        {patient.riskLabel}
                      </span>
                    </div>

                    {/* Clinical program */}
                    <div className="col-span-3">
                      <p className="font-body text-ink-secondary">{patient.program}</p>
                      <p className="font-body-sm text-ink-muted">{patient.programDetail}</p>
                    </div>

                    {/* Last contact */}
                    <div className="col-span-2">
                      <p className="font-body text-ink-secondary">{patient.lastContact}</p>
                      <p className="font-body-sm text-ink-muted">{patient.contactType}</p>
                    </div>

                    {/* Actions */}
                    <div className="col-span-1 text-right">
                      <button type="button" className="p-2 text-outline hover:text-primary transition-colors">
                        <span className="material-symbols-outlined">more_vert</span>
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>

            {/* Pagination footer */}
            <div className="px-6 py-4 bg-surface-container-low flex justify-between items-center border-t border-border-subtle">
              <p className="font-body-sm text-ink-muted">
                Showing <span className="font-bold text-ink-primary">1-4</span> of 1,284 patients
              </p>
              <div className="flex items-center gap-2">
                <button type="button" disabled className={paginationDisabled}>
                  <span className="material-symbols-outlined text-sm">chevron_left</span>
                </button>
                <button type="button" className={paginationActive}>1</button>
                <button type="button" className={paginationInactive}>2</button>
                <button type="button" className={paginationInactive}>3</button>
                <span className="text-ink-muted px-1">...</span>
                <button type="button" className={paginationInactive}>321</button>
                <button type="button" className={paginationInactive}>
                  <span className="material-symbols-outlined text-sm">chevron_right</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}

export default PatientDatabase