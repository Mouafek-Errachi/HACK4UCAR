import { useState, useEffect } from 'react'
import { BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { fetchResearchSummary, fetchPublications } from '../lib/api'

const COLORS = ['#4f9cf9', '#34d399', '#f472b6', '#fbbf24', '#8b5cf6']

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, padding: '10px 14px', fontSize: 12 }}>
      <p style={{ color: 'var(--text-muted)', marginBottom: 6 }}>{label}</p>
      {payload.map((p, i) => (<p key={i} style={{ color: p.color }}>{p.name}: <b>{p.value}</b></p>))}
    </div>
  )
}

function KpiCard({ label, value, unit = '', icon, color, badge }) {
  return (
    <div className="kpi-card" style={{ '--accent-color': color }}>
      <div className="kpi-card-header">
        <div className="kpi-icon" style={{ color }}>{icon}</div>
        {badge && <span className={`kpi-badge badge-${badge.type}`}>{badge.text}</span>}
      </div>
      <div className="kpi-value" style={{ color }}>{value}<span style={{ fontSize: 14, color: 'var(--text-muted)', fontWeight: 500 }}>{unit}</span></div>
      <div className="kpi-label">{label}</div>
    </div>
  )
}

export default function ResearchPage({ selectedFaculty, selectedYear }) {
  const [research, setResearch] = useState([])
  const [pubs, setPubs] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([fetchResearchSummary(), fetchPublications()])
      .then(([r, p]) => { setResearch(r); setPubs(p) })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-screen"><div className="spinner" /><p>Loading Research KPIs…</p></div>

  const filtered = research.filter(r =>
    (!selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)) &&
    (!selectedYear || String(r.year) === String(selectedYear))
  )

  const totalPubs = filtered.reduce((a, r) => a + (r.publication_count || 0), 0)
  const totalIntlPubs = filtered.reduce((a, r) => a + (r.intl_pub_count || 0), 0)
  const activeProjects = filtered.reduce((a, r) => a + (r.active_projects || 0), 0)
  const totalFunding = filtered.reduce((a, r) => a + (r.total_funding || 0), 0)
  const totalPatents = filtered.reduce((a, r) => a + (r.patents_filed || 0), 0)
  const intlRate = totalPubs ? ((totalIntlPubs / totalPubs) * 100).toFixed(1) : '—'

  const faculties = [...new Set(research.map(r => r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'))]
  const years = [...new Set(research.map(r => String(r.year)))].sort()

  const pubTrend = years.map(yr => {
    const obj = { year: yr }
    research.filter(r => String(r.year) === yr).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      obj[f] = r.publication_count
      obj[`${f}_intl`] = r.intl_pub_count
    })
    return obj
  })

  const fundingData = years.map(yr => {
    const obj = { year: yr }
    research.filter(r => String(r.year) === yr).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      obj[f] = r.total_funding
    })
    return obj
  })

  // Pub type breakdown
  const byType = {}
  pubs.forEach(p => { byType[p.pub_type] = (byType[p.pub_type] || 0) + 1 })
  const pubTypePie = Object.entries(byType).map(([type, count]) => ({ name: type.replace('_', ' '), value: count }))

  // Citations
  const topCited = [...pubs].sort((a, b) => (b.citation_count || 0) - (a.citation_count || 0)).slice(0, 5)

  return (
    <div>
      <div className="section-title">🔬 Research & Innovation — Overview</div>

      <div className="kpi-grid">
        <KpiCard label="Total Publications" value={totalPubs} color="var(--accent-blue)" icon="📄" badge={{ type: 'up', text: '↑ 7 YoY' }} />
        <KpiCard label="International Pubs" value={totalIntlPubs} color="var(--accent-cyan)" icon="🌐" />
        <KpiCard label="Intl Pub Rate" value={intlRate} unit="%" color="var(--accent-purple)" icon="📊" />
        <KpiCard label="Active Projects" value={activeProjects} color="var(--accent-green)" icon="🧪" />
        <KpiCard label="Research Funding" value={`${(totalFunding / 1e6).toFixed(2)}M`} unit=" TND" color="var(--accent-amber)" icon="💡" badge={{ type: 'up', text: '↑ 18%' }} />
        <KpiCard label="Patents Filed" value={totalPatents} color="var(--accent-pink)" icon="🏛️" />
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Publication Count Trend</div><div className="chart-subtitle">Total publications per faculty/year</div></div></div>
          <ResponsiveContainer width="100%" height={230}>
            <BarChart data={pubTrend} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {faculties.map((f, i) => <Bar key={f} dataKey={f} fill={COLORS[i]} radius={[4, 4, 0, 0]} />)}
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Research Funding Trend</div><div className="chart-subtitle">TND per faculty per year</div></div></div>
          <ResponsiveContainer width="100%" height={230}>
            <LineChart data={fundingData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} tickFormatter={v => `${(v / 1e3).toFixed(0)}K`} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {faculties.map((f, i) => <Line key={f} type="monotone" dataKey={f} stroke={COLORS[i]} strokeWidth={2.5} dot={{ r: 4 }} />)}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Publication Types</div><div className="chart-subtitle">Articles, conferences, books…</div></div></div>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={pubTypePie} cx="50%" cy="50%" outerRadius={80} paddingAngle={4} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={false}>
                {pubTypePie.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Top Cited Publications</div><div className="chart-subtitle">Top 5 by citation count</div></div></div>
          <table className="data-table">
            <thead>
              <tr><th>Title</th><th>Year</th><th>Citations</th><th>Scope</th></tr>
            </thead>
            <tbody>
              {topCited.map((p, i) => (
                <tr key={i}>
                  <td style={{ color: 'var(--text-primary)', maxWidth: 200 }}>{p.title?.substring(0, 35)}{p.title?.length > 35 ? '…' : ''}</td>
                  <td style={{ color: 'var(--text-muted)' }}>{p.publication_year}</td>
                  <td><span style={{ color: 'var(--accent-amber)', fontWeight: 700 }}>{p.citation_count}</span></td>
                  <td><span className={`pill ${p.is_international ? 'pill-blue' : 'pill-green'}`}>{p.is_international ? 'Intl' : 'National'}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
