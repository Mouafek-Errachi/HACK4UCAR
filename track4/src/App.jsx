import { useState, useEffect } from 'react'
import './index.css'
import { fetchAcademicSummary, fetchFinanceSummary, fetchResearchSummary, fetchEsgSummary, fetchFaculties, fetchPartnershipSummary, fetchAlerts } from './lib/api'
import AcademicPage from './pages/AcademicPage'
import FinancePage from './pages/FinancePage'
import ESGPage from './pages/ESGPage'
import HRPage from './pages/HRPage'
import ResearchPage from './pages/ResearchPage'
import PartnershipsPage from './pages/PartnershipsPage'
import AIInsightsPage from './pages/AIInsightsPage'
import AlertsPanel from './components/AlertsPanel'
import ChatBot from './components/ChatBot'

const NAV = [
  { id: 'overview', label: 'Overview', icon: '🏛️', group: 'Main' },
  { id: 'academic', label: 'Academic Excellence', icon: '📚', group: 'Domains' },
  { id: 'finance', label: 'Finance', icon: '💰', group: 'Domains' },
  { id: 'hr', label: 'Human Resources', icon: '👥', group: 'Domains' },
  { id: 'research', label: 'Research', icon: '🔬', group: 'Domains' },
  { id: 'esg', label: 'ESG & Sustainability', icon: '🌱', group: 'Domains' },
  { id: 'partnerships', label: 'Partnerships', icon: '🤝', group: 'Domains' },
  { id: 'ai', label: 'AI Insights', icon: '🤖', group: 'Intelligence' },
]

const FACULTY_OPTIONS = [
  { label: 'All', value: '' },
  { label: 'ENSTAB', value: 'ENSTAB' },
  { label: 'FSB', value: 'FSB' },
  { label: 'EPT', value: 'EPT' },
]

const YEAR_OPTIONS = [
  { label: 'All Years', value: '' },
  { label: '2022-2023', value: '2022-2023' },
  { label: '2023-2024', value: '2023-2024' },
  { label: '2024-2025', value: '2024-2025' },
]

function OverviewPage({ selectedFaculty }) {
  const [academic, setAcademic] = useState([])
  const [finance, setFinance] = useState([])
  const [research, setResearch] = useState([])
  const [esg, setEsg] = useState([])
  const [partnerships, setPartnerships] = useState([])
  const [faculties, setFaculties] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      fetchAcademicSummary(), fetchFinanceSummary(),
      fetchResearchSummary(), fetchEsgSummary(),
      fetchPartnershipSummary(), fetchFaculties()
    ]).then(([a, f, r, e, p, fac]) => {
      setAcademic(a); setFinance(f); setResearch(r)
      setEsg(e); setPartnerships(p); setFaculties(fac)
    }).finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-screen"><div className="spinner" /><p>Loading dashboard…</p></div>

  const latestAcademic = academic.filter(r => r.academic_year === '2024-2025' &&
    (!selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)))
  const latestFinance = finance.filter(r => r.fiscal_year === 2024 &&
    (!selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)))
  const latestResearch = research.filter(r => r.year === 2024 &&
    (!selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)))
  const latestEsg = esg.filter(r => r.year === 2024 &&
    (!selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)))
  const latestPartner = partnerships.filter(r => r.academic_year === '2023-2024' &&
    (!selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)))

  const totalStudents = latestAcademic.reduce((a, r) => a + (r.total_students || 0), 0)
  const avgSuccess = latestAcademic.length ? (latestAcademic.reduce((a, r) => a + (r.success_rate || 0), 0) / latestAcademic.length).toFixed(1) : '—'
  const totalBudget = latestFinance.reduce((a, r) => a + (r.total_allocated || 0), 0)
  const avgExec = latestFinance.length ? (latestFinance.reduce((a, r) => a + (r.execution_rate || 0), 0) / latestFinance.length).toFixed(1) : '—'
  const totalPubs = latestResearch.reduce((a, r) => a + (r.publication_count || 0), 0)
  const totalFunding = latestResearch.reduce((a, r) => a + (r.total_funding || 0), 0)
  const avgCO2 = latestEsg.length ? (latestEsg.reduce((a, r) => a + (r.total_co2_kg || 0), 0) / latestEsg.length / 1000).toFixed(0) : '—'
  const totalAgreements = latestPartner.reduce((a, r) => a + (r.active_agreements || 0), 0)

  const domainCards = [
    { title: 'Academic Excellence', value: avgSuccess + '%', label: 'Avg Success Rate', sub: `${totalStudents.toLocaleString()} students`, color: 'var(--accent-blue)', icon: '📚' },
    { title: 'Financial Health', value: `${(totalBudget / 1e6).toFixed(1)}M TND`, label: 'Total Budget', sub: `${avgExec}% execution rate`, color: 'var(--accent-green)', icon: '💰' },
    { title: 'Research Output', value: totalPubs.toString(), label: 'Publications (2024)', sub: `${(totalFunding / 1e6).toFixed(2)}M TND funding`, color: 'var(--accent-purple)', icon: '🔬' },
    { title: 'ESG Performance', value: `${avgCO2}K kg`, label: 'CO₂ per faculty', sub: 'Latest year avg', color: 'var(--accent-cyan)', icon: '🌱' },
    { title: 'Partnerships', value: totalAgreements.toString(), label: 'Active Agreements', sub: 'International & national', color: 'var(--accent-amber)', icon: '🤝' },
  ]

  return (
    <div>
      {/* University banner */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(79,156,249,0.12) 0%, rgba(139,92,246,0.12) 100%)',
        border: '1px solid rgba(79,156,249,0.2)',
        borderRadius: 'var(--radius)',
        padding: '24px 28px',
        marginBottom: 28,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: 16,
      }}>
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 800, marginBottom: 4 }}>
            🏛️ Université de Carthage (UCAR)
          </h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            Chancellor Strategic Intelligence Dashboard · {new Date().toLocaleDateString('fr-TN', { year: 'numeric', month: 'long', day: 'numeric' })}
          </p>
        </div>
        <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          {faculties.map(f => (
            <div key={f.faculty_id} style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 2 }}>{f.faculty_name.split(' - ')[0]}</div>
              <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{f.city} · {f.dean_name}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="section-title">🎯 Strategic KPI Overview</div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 16, marginBottom: 28 }}>
        {domainCards.map((card, i) => (
          <div key={i} className="kpi-card" style={{ '--accent-color': card.color }}>
            <div className="kpi-card-header">
              <span style={{ fontSize: 24 }}>{card.icon}</span>
              <span style={{ fontSize: 10, color: card.color, fontWeight: 600, background: `${card.color}20`, padding: '2px 8px', borderRadius: 12 }}>{card.title}</span>
            </div>
            <div className="kpi-value" style={{ color: card.color, fontSize: 22 }}>{card.value}</div>
            <div className="kpi-label">{card.label}</div>
            <div className="kpi-sub">{card.sub}</div>
          </div>
        ))}
      </div>

      <div className="section-title">🏛️ Faculty Profiles</div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 28 }}>
        {faculties
          .filter(f => !selectedFaculty || f.faculty_name.includes(selectedFaculty))
          .map((f, i) => {
            const colors = ['var(--faculty-1)', 'var(--faculty-2)', 'var(--faculty-3)']
            const acadData = academic.filter(a => a.faculty_id === f.faculty_id)
            const latestAcad = acadData.sort((a, b) => b.academic_year.localeCompare(a.academic_year))[0]
            const finData = finance.filter(a => a.faculty_id === f.faculty_id)
            const latestFin = finData.sort((a, b) => b.fiscal_year - a.fiscal_year)[0]
            return (
              <div key={f.faculty_id} className="chart-card" style={{ borderTop: `3px solid ${colors[i]}` }}>
                <div style={{ fontWeight: 700, marginBottom: 8, color: colors[i] }}>{f.faculty_name.split(' - ')[0]}</div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 12 }}>{f.city} · Est. {f.established_year}</div>
                <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 4 }}>Dean: {f.dean_name}</div>
                {latestAcad && (
                  <>
                    <div style={{ fontSize: 12, marginTop: 10, display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: 'var(--text-muted)' }}>Students</span>
                      <span style={{ fontWeight: 600 }}>{latestAcad.total_students || '—'}</span>
                    </div>
                    <div style={{ fontSize: 12, display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: 'var(--text-muted)' }}>Success Rate</span>
                      <span style={{ fontWeight: 600, color: 'var(--accent-green)' }}>{latestAcad.success_rate ? latestAcad.success_rate.toFixed(1) + '%' : '—'}</span>
                    </div>
                    <div style={{ fontSize: 12, display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: 'var(--text-muted)' }}>Attendance</span>
                      <span style={{ fontWeight: 600 }}>{latestAcad.attendance_rate ? latestAcad.attendance_rate.toFixed(1) + '%' : '—'}</span>
                    </div>
                  </>
                )}
                {latestFin && (
                  <div style={{ fontSize: 12, display: 'flex', justifyContent: 'space-between', marginTop: 4 }}>
                    <span style={{ color: 'var(--text-muted)' }}>Budget Exec</span>
                    <span style={{ fontWeight: 600, color: 'var(--accent-amber)' }}>{latestFin.execution_rate ? latestFin.execution_rate.toFixed(1) + '%' : '—'}</span>
                  </div>
                )}
              </div>
            )
          })}
      </div>
    </div>
  )
}

export default function App() {
  const [page, setPage] = useState('overview')
  const [selectedFaculty, setSelectedFaculty] = useState('')
  const [selectedYear, setSelectedYear] = useState('')
  const [alertsOpen, setAlertsOpen] = useState(false)
  const [alertCount, setAlertCount] = useState(0)

  useEffect(() => {
    fetchAlerts(selectedFaculty)
      .then(d => setAlertCount(d?.summary?.total || 0))
      .catch(() => setAlertCount(0))
  }, [selectedFaculty])

  const groups = [...new Set(NAV.map(n => n.group))]

  const pageTitle = NAV.find(n => n.id === page)?.label || 'Dashboard'

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-badge">
            <div className="logo-icon">UC</div>
            <div>
              <div className="logo-text">UCAR Nexus</div>
              <div className="logo-sub">CHANCELLOR DASHBOARD</div>
            </div>
          </div>
        </div>

        <nav className="sidebar-nav">
          {groups.map(group => (
            <div key={group} className="nav-group">
              <div className="nav-group-label">{group}</div>
              {NAV.filter(n => n.group === group).map(item => (
                <div key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`}
                  onClick={() => setPage(item.id)}>
                  <span style={{ fontSize: 16 }}>{item.icon}</span>
                  {item.label}
                </div>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="db-status">
            <div className="db-dot" />
            Supabase · 45 tables · Live
          </div>
        </div>
      </aside>

      {/* Main */}
      <div className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <h1>{NAV.find(n => n.id === page)?.icon} {pageTitle}</h1>
            <p>Université de Carthage · Academic Intelligence Platform</p>
          </div>
          <div className="topbar-right">
            <div className="faculty-filter">
              {FACULTY_OPTIONS.map(f => (
                <button key={f.value} className={`faculty-btn ${selectedFaculty === f.value ? 'active' : ''}`}
                  onClick={() => setSelectedFaculty(f.value)}>
                  {f.label}
                </button>
              ))}
            </div>
            <select className="year-select" value={selectedYear} onChange={e => setSelectedYear(e.target.value)}>
              {YEAR_OPTIONS.map(y => <option key={y.value} value={y.value}>{y.label}</option>)}
            </select>
            <button className="alert-bell" onClick={() => setAlertsOpen(!alertsOpen)} style={{
              position: 'relative', background: 'rgba(255,255,255,0.06)', border: '1px solid var(--border)',
              borderRadius: 10, width: 40, height: 40, cursor: 'pointer', fontSize: 18,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              🔔
              {alertCount > 0 && (
                <span style={{
                  position: 'absolute', top: -4, right: -4, background: 'var(--accent-red)',
                  color: '#fff', fontSize: 9, fontWeight: 700, borderRadius: '50%',
                  width: 18, height: 18, display: 'flex', alignItems: 'center', justifyContent: 'center',
                }}>{alertCount}</span>
              )}
            </button>
          </div>
        </header>

        <main className="page-content">
          {page === 'overview' && <OverviewPage selectedFaculty={selectedFaculty} selectedYear={selectedYear} />}
          {page === 'academic' && <AcademicPage selectedFaculty={selectedFaculty} selectedYear={selectedYear} />}
          {page === 'finance' && <FinancePage selectedFaculty={selectedFaculty} selectedYear={selectedYear} />}
          {page === 'hr' && <HRPage selectedFaculty={selectedFaculty} selectedYear={selectedYear} />}
          {page === 'research' && <ResearchPage selectedFaculty={selectedFaculty} selectedYear={selectedYear} />}
          {page === 'esg' && <ESGPage selectedFaculty={selectedFaculty} />}
          {page === 'partnerships' && <PartnershipsPage selectedFaculty={selectedFaculty} selectedYear={selectedYear} />}
          {page === 'ai' && <AIInsightsPage selectedFaculty={selectedFaculty} />}
        </main>

        <AlertsPanel isOpen={alertsOpen} onClose={() => setAlertsOpen(false)} selectedFaculty={selectedFaculty} />
      </div>
      <ChatBot />
    </div>
  )
}
