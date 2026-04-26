import { useState, useEffect } from 'react'
import {
  BarChart, Bar, LineChart, Line, AreaChart, Area,
  PieChart, Pie, Cell, RadarChart, Radar, PolarGrid,
  PolarAngleAxis, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend
} from 'recharts'
import {
  fetchAcademicSummary, fetchGrades, fetchEnrollmentTrend
} from '../lib/api'

const COLORS = ['#4f9cf9', '#34d399', '#f472b6']
const FACULTY_SHORT = { ENSTAB: 'ENSTAB', FSB: 'FSB', EPT: 'EPT' }

function KpiCard({ label, value, unit = '', icon, color, badge, sub }) {
  return (
    <div className="kpi-card" style={{ '--accent-color': color }}>
      <div className="kpi-card-header">
        <div className="kpi-icon" style={{ color }}>{icon}</div>
        {badge && <span className={`kpi-badge badge-${badge.type}`}>{badge.text}</span>}
      </div>
      <div className="kpi-value" style={{ color }}>{value}<span style={{ fontSize: 14, color: 'var(--text-muted)', fontWeight: 500 }}>{unit}</span></div>
      <div className="kpi-label">{label}</div>
      {sub && <div className="kpi-sub">{sub}</div>}
    </div>
  )
}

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

export default function AcademicPage({ selectedFaculty, selectedYear }) {
  const [summary, setSummary] = useState([])
  const [grades, setGrades] = useState([])
  const [enrollment, setEnrollment] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([fetchAcademicSummary(), fetchGrades(), fetchEnrollmentTrend()])
      .then(([s, g, e]) => { setSummary(s); setGrades(g); setEnrollment(e) })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-screen"><div className="spinner" /><p>Loading Academic KPIs…</p></div>

  // Filter
  const filteredSummary = summary.filter(r => {
    const match = !selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)
    const yearMatch = !selectedYear || r.academic_year === selectedYear
    return match && yearMatch
  })

  // Aggregate for overview cards
  const totalStudents = filteredSummary.reduce((a, r) => a + (r.total_students || 0), 0)
  const avgSuccess = filteredSummary.length ? (filteredSummary.reduce((a, r) => a + (r.success_rate || 0), 0) / filteredSummary.length).toFixed(1) : '—'
  const avgAttendance = filteredSummary.length ? (filteredSummary.reduce((a, r) => a + (r.attendance_rate || 0), 0) / filteredSummary.length).toFixed(1) : '—'
  const avgDropout = filteredSummary.length ? (filteredSummary.reduce((a, r) => a + (r.dropout_rate || 0), 0) / filteredSummary.length).toFixed(1) : '—'
  const avgGrade = filteredSummary.length ? (filteredSummary.reduce((a, r) => a + (r.avg_grade || 0), 0) / filteredSummary.length).toFixed(1) : '—'
  const avgProgression = filteredSummary.length ? (filteredSummary.reduce((a, r) => a + (r.progression_rate || 0), 0) / filteredSummary.length).toFixed(1) : '—'

  // Chart: success/dropout by faculty/year
  const byFaculty = {}
  summary.forEach(r => {
    const name = r.dim_faculty?.faculty_name?.split(' - ')[0] || r.dim_faculty?.faculty_name || 'Unknown'
    if (!byFaculty[name]) byFaculty[name] = {}
    byFaculty[name][r.academic_year] = r
  })

  const years = [...new Set(summary.map(r => r.academic_year))].sort()
  const faculties = [...new Set(summary.map(r => r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'))]

  // Success rate by faculty per year for grouped bar
  const successData = years.map(yr => {
    const obj = { year: yr }
    faculties.forEach(f => { obj[f] = byFaculty[f]?.[yr]?.success_rate || 0 })
    return obj
  })

  // Attendance trend
  const attendanceData = years.map(yr => {
    const obj = { year: yr }
    faculties.forEach(f => { obj[f] = byFaculty[f]?.[yr]?.attendance_rate || 0 })
    return obj
  })

  // Grade distribution pie
  const passCount = grades.filter(g => g.is_pass).length
  const failCount = grades.filter(g => !g.is_pass).length
  const repeatCount = grades.filter(g => g.is_repeat).length
  const gradeDistribution = [
    { name: 'Passed', value: passCount },
    { name: 'Failed', value: failCount },
    { name: 'Repeated', value: repeatCount },
  ]

  // Enrollment status breakdown
  const statusCounts = {}
  enrollment.forEach(e => { statusCounts[e.status] = (statusCounts[e.status] || 0) + 1 })
  const enrollData = Object.entries(statusCounts).map(([status, count]) => ({ status, count }))

  return (
    <div>
      <div className="section-title">📚 Academic Excellence — Overview</div>

      <div className="kpi-grid">
        <KpiCard label="Total Students" value={totalStudents.toLocaleString()} color="var(--accent-blue)"
          icon="👨‍🎓" badge={{ type: 'up', text: '+5.2%' }} />
        <KpiCard label="Success Rate" value={avgSuccess} unit="%" color="var(--accent-green)"
          icon="✅" badge={{ type: 'up', text: '↑ 3.6%' }} />
        <KpiCard label="Attendance Rate" value={avgAttendance} unit="%" color="var(--accent-cyan)"
          icon="📋" badge={{ type: 'up', text: '↑ 1.3%' }} />
        <KpiCard label="Dropout Rate" value={avgDropout} unit="%" color="var(--accent-red)"
          icon="⚠️" badge={{ type: 'down', text: '↓ 1.4%' }} />
        <KpiCard label="Avg Grade /20" value={avgGrade} color="var(--accent-purple)"
          icon="🎯" badge={{ type: 'up', text: '↑ 0.4' }} />
        <KpiCard label="Progression Rate" value={avgProgression} unit="%" color="var(--accent-amber)"
          icon="📈" badge={{ type: 'up', text: '↑ 2.1%' }} />
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header">
            <div><div className="chart-title">Success Rate by Faculty</div><div className="chart-subtitle">% students passing all courses</div></div>
          </div>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={successData} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis domain={[60, 100]} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} unit="%" />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {faculties.map((f, i) => <Bar key={f} dataKey={f} fill={COLORS[i]} radius={[4, 4, 0, 0]} />)}
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <div className="chart-header">
            <div><div className="chart-title">Attendance Rate Trend</div><div className="chart-subtitle">% sessions attended per faculty</div></div>
          </div>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={attendanceData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis domain={[75, 100]} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} unit="%" />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {faculties.map((f, i) => <Line key={f} type="monotone" dataKey={f} stroke={COLORS[i]} strokeWidth={2.5} dot={{ r: 4 }} />)}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header">
            <div><div className="chart-title">Grade Outcomes</div><div className="chart-subtitle">Pass / Fail / Repeat distribution</div></div>
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={gradeDistribution} cx="50%" cy="50%" innerRadius={55} outerRadius={85} paddingAngle={4} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={false}>
                {gradeDistribution.map((_, i) => <Cell key={i} fill={['var(--accent-green)', 'var(--accent-red)', 'var(--accent-amber)'][i]} />)}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <div className="chart-header">
            <div><div className="chart-title">Enrollment Status Breakdown</div><div className="chart-subtitle">Distribution of student statuses</div></div>
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={enrollData} layout="vertical" barSize={20}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis type="category" dataKey="status" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} width={100} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                {enrollData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
