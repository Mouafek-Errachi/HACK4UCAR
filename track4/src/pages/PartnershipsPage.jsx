import { useState, useEffect } from 'react'
import { fetchPartnershipSummary, fetchAgreements } from '../lib/api'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, PieChart, Pie, Legend } from 'recharts'

const URGENCY_COLORS = { expired: '#ef4444', critical: '#f97316', attention: '#fbbf24', safe: '#34d399' }
const URGENCY_LABELS = { expired: '🔴 Expired', critical: '🟠 < 90 days', attention: '🟡 < 180 days', safe: '🟢 Active' }
const TYPE_COLORS = { erasmus: '#4f9cf9', research: '#a78bfa', industrial: '#34d399', bilateral: '#fbbf24', double_degree: '#f472b6' }

export default function PartnershipsPage({ selectedFaculty, selectedYear }) {
  const [summary, setSummary] = useState([])
  const [agreementsData, setAgreementsData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    const facultyMap = { ENSTAB: 'a0000000-0000-0000-0000-000000000001', FSB: 'a0000000-0000-0000-0000-000000000002', EPT: 'a0000000-0000-0000-0000-000000000003' }
    const facId = facultyMap[selectedFaculty] || null
    Promise.all([
      fetchPartnershipSummary(),
      fetchAgreements(facId).catch(() => null),
    ]).then(([s, ag]) => {
      setSummary(s)
      setAgreementsData(ag)
    }).finally(() => setLoading(false))
  }, [selectedFaculty])

  if (loading) return <div className="loading-screen"><div className="spinner" /><p>Loading partnerships…</p></div>

  const filtered = summary.filter(r => !selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty))
  const latest = filtered.length > 0 ? filtered[filtered.length - 1] : {}
  const agreements = agreementsData?.agreements || []
  const agSummary = agreementsData?.summary || {}

  // Chart data
  const mobilityData = filtered.map(r => ({
    year: r.academic_year,
    outgoing: r.students_outgoing || 0,
    incoming: r.students_incoming || 0,
    balance: (r.students_outgoing || 0) - (r.students_incoming || 0),
  }))

  const typeDistribution = {}
  agreements.forEach(ag => {
    const t = ag.agreement_type || 'other'
    typeDistribution[t] = (typeDistribution[t] || 0) + 1
  })
  const typeChartData = Object.entries(typeDistribution).map(([name, value]) => ({
    name: name.replace('_', ' ').replace(/^\w/, c => c.toUpperCase()),
    value,
    color: TYPE_COLORS[name] || '#6b7280',
  }))

  const countryDistribution = {}
  agreements.forEach(ag => {
    const c = ag.partner_country || 'Unknown'
    countryDistribution[c] = (countryDistribution[c] || 0) + 1
  })
  const countryChartData = Object.entries(countryDistribution).map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)

  return (
    <div>
      <div className="section-title">🤝 PARTNERSHIPS & INTERNATIONAL COOPERATION</div>

      {/* KPI Cards */}
      <div className="kpi-grid">
        <div className="kpi-card" style={{ '--accent-color': 'var(--accent-blue)' }}>
          <div className="kpi-card-header"><span style={{ fontSize: 22 }}>📋</span></div>
          <div className="kpi-value" style={{ color: 'var(--accent-blue)' }}>{agSummary.total || latest.active_agreements || 0}</div>
          <div className="kpi-label">Total Agreements</div>
          <div className="kpi-sub">{agSummary.international || 0} international · {agSummary.active || 0} active</div>
        </div>
        <div className="kpi-card" style={{ '--accent-color': agSummary.expired_count > 0 ? 'var(--accent-red)' : 'var(--accent-green)' }}>
          <div className="kpi-card-header"><span style={{ fontSize: 22 }}>⏰</span></div>
          <div className="kpi-value" style={{ color: agSummary.expired_count > 0 ? 'var(--accent-red)' : 'var(--accent-green)' }}>
            {agSummary.expired_count || 0}
          </div>
          <div className="kpi-label">Expired Agreements</div>
          <div className="kpi-sub">{agSummary.expiring_soon || 0} expiring within 90 days</div>
        </div>
        <div className="kpi-card" style={{ '--accent-color': 'var(--accent-cyan)' }}>
          <div className="kpi-card-header"><span style={{ fontSize: 22 }}>✈️</span></div>
          <div className="kpi-value" style={{ color: 'var(--accent-cyan)' }}>{latest.students_outgoing || 0}</div>
          <div className="kpi-label">Students Outgoing</div>
          <div className="kpi-sub">{latest.students_incoming || 0} incoming · Balance: {(latest.students_outgoing || 0) - (latest.students_incoming || 0) > 0 ? '+' : ''}{(latest.students_outgoing || 0) - (latest.students_incoming || 0)}</div>
        </div>
        <div className="kpi-card" style={{ '--accent-color': 'var(--accent-purple)' }}>
          <div className="kpi-card-header"><span style={{ fontSize: 22 }}>🌐</span></div>
          <div className="kpi-value" style={{ color: 'var(--accent-purple)' }}>{latest.intl_projects || 0}</div>
          <div className="kpi-label">International Projects</div>
          <div className="kpi-sub">Network: {latest.network_size || 0} partner institutions</div>
        </div>
      </div>

      {/* Agreement Timeline Table */}
      <div className="chart-card" style={{ marginTop: 20 }}>
        <div className="chart-header">
          <div>
            <div className="chart-title">📋 Agreement Registry</div>
            <div className="chart-subtitle">Partner institutions with start/end dates and expiry status</div>
          </div>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: '0 6px', fontSize: 12 }}>
            <thead>
              <tr style={{ color: 'var(--text-muted)', textAlign: 'left', fontSize: 10, textTransform: 'uppercase', letterSpacing: 1 }}>
                <th style={{ padding: '4px 10px' }}>Partner</th>
                <th style={{ padding: '4px 10px' }}>Type</th>
                <th style={{ padding: '4px 10px' }}>Faculty</th>
                <th style={{ padding: '4px 10px' }}>Domains</th>
                <th style={{ padding: '4px 10px' }}>Start</th>
                <th style={{ padding: '4px 10px' }}>End</th>
                <th style={{ padding: '4px 10px' }}>Status</th>
                <th style={{ padding: '4px 10px' }}>Signed By</th>
              </tr>
            </thead>
            <tbody>
              {agreements.map((ag, i) => (
                <tr key={ag.agreement_id || i} style={{
                  background: ag.urgency === 'expired' ? 'rgba(239,68,68,0.08)' : ag.urgency === 'critical' ? 'rgba(249,115,22,0.06)' : 'var(--bg-card)',
                  borderLeft: `3px solid ${URGENCY_COLORS[ag.urgency]}`,
                }}>
                  <td style={{ padding: '10px' }}>
                    <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{ag.partner_name}</div>
                    <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>
                      {ag.partner_city}, {ag.partner_country}
                      {ag.partner_ranking && <span> · Rank #{ag.partner_ranking}</span>}
                    </div>
                  </td>
                  <td style={{ padding: '10px' }}>
                    <span style={{ padding: '2px 8px', borderRadius: 8, fontSize: 10, fontWeight: 600, background: `${TYPE_COLORS[ag.agreement_type] || '#6b7280'}20`, color: TYPE_COLORS[ag.agreement_type] || '#6b7280' }}>
                      {ag.agreement_type?.replace('_', ' ').toUpperCase()}
                    </span>
                  </td>
                  <td style={{ padding: '10px', color: 'var(--text-secondary)' }}>{ag.faculty_short}</td>
                  <td style={{ padding: '10px', color: 'var(--text-secondary)', maxWidth: 140, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{ag.domains_covered}</td>
                  <td style={{ padding: '10px', color: 'var(--text-muted)', fontFamily: 'monospace', fontSize: 11 }}>
                    {new Date(ag.start_date).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })}
                  </td>
                  <td style={{ padding: '10px', fontFamily: 'monospace', fontSize: 11, color: URGENCY_COLORS[ag.urgency] }}>
                    {new Date(ag.end_date).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })}
                  </td>
                  <td style={{ padding: '10px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      <span style={{ width: 8, height: 8, borderRadius: '50%', background: URGENCY_COLORS[ag.urgency] }} />
                      <span style={{ fontSize: 11, color: URGENCY_COLORS[ag.urgency], fontWeight: 600 }}>
                        {ag.urgency === 'expired' ? `Expired ${Math.abs(ag.days_left)}d ago`
                          : ag.urgency === 'critical' ? `${ag.days_left}d left ⚠️`
                          : ag.urgency === 'attention' ? `${ag.days_left}d left`
                          : `${ag.days_left}d remaining`}
                      </span>
                    </div>
                  </td>
                  <td style={{ padding: '10px', color: 'var(--text-muted)', fontSize: 11 }}>{ag.signed_by}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Charts row */}
      <div className="chart-grid chart-grid-2" style={{ marginTop: 16 }}>
        {/* Mobility Trend */}
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">✈️ Student Mobility Trend</div><div className="chart-subtitle">Outgoing vs incoming students per year</div></div></div>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={mobilityData} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
              <XAxis dataKey="year" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#1a1f36', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="outgoing" name="Outgoing" fill="#4f9cf9" radius={[4, 4, 0, 0]} />
              <Bar dataKey="incoming" name="Incoming" fill="#34d399" radius={[4, 4, 0, 0]} />
              <Legend />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Agreement Types */}
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">📊 Agreement Types</div><div className="chart-subtitle">Distribution by cooperation type</div></div></div>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={typeChartData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} innerRadius={50} paddingAngle={3} label={({ name, value }) => `${name}: ${value}`}>
                {typeChartData.map((entry, i) => <Cell key={i} fill={entry.color} />)}
              </Pie>
              <Tooltip contentStyle={{ background: '#1a1f36', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Partner Countries */}
      <div className="chart-card" style={{ marginTop: 16 }}>
        <div className="chart-header"><div><div className="chart-title">🌍 Partner Countries</div><div className="chart-subtitle">Geographic distribution of partner institutions</div></div></div>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={countryChartData} layout="vertical" margin={{ left: 60 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
            <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis dataKey="name" type="category" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#1a1f36', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, fontSize: 12 }} />
            <Bar dataKey="value" name="Agreements" fill="#a78bfa" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
