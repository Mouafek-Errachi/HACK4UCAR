import { useState, useEffect } from 'react'
import { BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { fetchHrSummary, fetchTraining } from '../lib/api'

const COLORS = ['#4f9cf9', '#34d399', '#f472b6', '#fbbf24', '#8b5cf6']

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, padding: '10px 14px', fontSize: 12 }}>
      <p style={{ color: 'var(--text-muted)', marginBottom: 6 }}>{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }}>{p.name}: <b>{typeof p.value === 'number' ? p.value.toFixed(1) : p.value}</b></p>
      ))}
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

export default function HRPage({ selectedFaculty, selectedYear }) {
  const [hr, setHr] = useState([])
  const [training, setTraining] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([fetchHrSummary(), fetchTraining()])
      .then(([h, t]) => { setHr(h); setTraining(t) })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-screen"><div className="spinner" /><p>Loading HR KPIs…</p></div>

  const filtered = hr.filter(r => {
    const fMatch = !selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)
    const yMatch = !selectedYear || r.academic_year === selectedYear
    return fMatch && yMatch
  })

  const totalTeaching = filtered.reduce((a, r) => a + (r.teaching_headcount || 0), 0)
  const totalAdmin = filtered.reduce((a, r) => a + (r.admin_headcount || 0), 0)
  const totalHeadcount = filtered.reduce((a, r) => a + (r.total_headcount || 0), 0)
  const avgAbsenteeism = filtered.length ? (filtered.reduce((a, r) => a + (r.absenteeism_rate || 0), 0) / filtered.length).toFixed(2) : '—'
  const avgTrainingHrs = filtered.length ? (filtered.reduce((a, r) => a + (r.avg_training_hrs || 0), 0) / filtered.length).toFixed(1) : '—'
  const avgTeachLoad = filtered.length ? (filtered.reduce((a, r) => a + (r.avg_teaching_load_hrs || 0), 0) / filtered.length).toFixed(1) : '—'

  const faculties = [...new Set(hr.map(r => r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'))]
  const years = [...new Set(hr.map(r => r.academic_year))].sort()

  // Headcount stacked data
  const headcountData = years.map(yr => {
    const obj = { year: yr }
    hr.filter(r => r.academic_year === yr).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      obj[`${f}_teaching`] = r.teaching_headcount
      obj[`${f}_admin`] = r.admin_headcount
    })
    return obj
  })

  const absentData = years.map(yr => {
    const obj = { year: yr }
    hr.filter(r => r.academic_year === yr).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      obj[f] = r.absenteeism_rate
    })
    return obj
  })

  const trainingData = years.map(yr => {
    const obj = { year: yr }
    hr.filter(r => r.academic_year === yr).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      obj[f] = r.avg_training_hrs
    })
    return obj
  })

  // Training by type
  const byType = {}
  training.forEach(t => { byType[t.type] = (byType[t.type] || 0) + (t.hours || 0) })
  const trainingTypePie = Object.entries(byType).map(([type, hours]) => ({ name: type, value: Math.round(hours) }))

  // Staff composition pie
  const staffComposition = [
    { name: 'Teaching', value: totalTeaching },
    { name: 'Administrative', value: totalAdmin },
  ]

  return (
    <div>
      <div className="section-title">👥 Human Resources — Overview</div>

      <div className="kpi-grid">
        <KpiCard label="Total Headcount" value={totalHeadcount} color="var(--accent-blue)" icon="👥" badge={{ type: 'up', text: '+8 YoY' }} />
        <KpiCard label="Teaching Staff" value={totalTeaching} color="var(--accent-purple)" icon="👨‍🏫" />
        <KpiCard label="Admin Staff" value={totalAdmin} color="var(--accent-cyan)" icon="🗂️" />
        <KpiCard label="Absenteeism Rate" value={avgAbsenteeism} unit="%" color="var(--accent-amber)" icon="⚠️" badge={{ type: 'down', text: '↓ 0.6%' }} />
        <KpiCard label="Avg Training Hours" value={avgTrainingHrs} unit=" hrs" color="var(--accent-green)" icon="📚" badge={{ type: 'up', text: '↑ 4 hrs' }} />
        <KpiCard label="Avg Teaching Load" value={avgTeachLoad} unit=" hrs/wk" color="var(--accent-pink)" icon="📖" />
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Staff Composition</div><div className="chart-subtitle">Teaching vs Administrative</div></div></div>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 24 }}>
            <ResponsiveContainer width="55%" height={200}>
              <PieChart>
                <Pie data={staffComposition} cx="50%" cy="50%" innerRadius={45} outerRadius={75} paddingAngle={4} dataKey="value" label={({ name, percent }) => `${(percent * 100).toFixed(0)}%`}>
                  <Cell fill="var(--accent-purple)" />
                  <Cell fill="var(--accent-cyan)" />
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div><span style={{ width: 10, height: 10, borderRadius: '50%', background: 'var(--accent-purple)', display: 'inline-block', marginRight: 8 }} /><span style={{ fontSize: 12 }}>Teaching: {totalTeaching}</span></div>
              <div><span style={{ width: 10, height: 10, borderRadius: '50%', background: 'var(--accent-cyan)', display: 'inline-block', marginRight: 8 }} /><span style={{ fontSize: 12 }}>Admin: {totalAdmin}</span></div>
            </div>
          </div>
        </div>

        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Absenteeism Rate Trend</div><div className="chart-subtitle">% of working days missed</div></div></div>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={absentData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis domain={[0, 8]} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} unit="%" />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {faculties.map((f, i) => <Line key={f} type="monotone" dataKey={f} stroke={COLORS[i]} strokeWidth={2.5} dot={{ r: 4 }} />)}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Avg Training Hours / Year</div><div className="chart-subtitle">Per faculty per academic year</div></div></div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={trainingData} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} unit=" hrs" />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {faculties.map((f, i) => <Bar key={f} dataKey={f} fill={COLORS[i]} radius={[4, 4, 0, 0]} />)}
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Training by Type</div><div className="chart-subtitle">Total hours by training category</div></div></div>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={trainingTypePie} cx="50%" cy="50%" outerRadius={80} paddingAngle={4} dataKey="value" label={({ name, value }) => `${name}: ${value}h`} labelLine={false}>
                {trainingTypePie.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
