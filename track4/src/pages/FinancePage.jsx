import { useState, useEffect } from 'react'
import { BarChart, Bar, LineChart, Line, AreaChart, Area, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { fetchFinanceSummary, fetchBudgetByDept } from '../lib/api'

const COLORS = ['#4f9cf9', '#34d399', '#f472b6']

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, padding: '10px 14px', fontSize: 12 }}>
      <p style={{ color: 'var(--text-muted)', marginBottom: 6 }}>{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }}>{p.name}: <b>{typeof p.value === 'number' ? p.value.toLocaleString() : p.value}</b></p>
      ))}
    </div>
  )
}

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

export default function FinancePage({ selectedFaculty, selectedYear }) {
  const [summary, setSummary] = useState([])
  const [budgets, setBudgets] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([fetchFinanceSummary(), fetchBudgetByDept()])
      .then(([s, b]) => { setSummary(s); setBudgets(b) })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-screen"><div className="spinner" /><p>Loading Financial KPIs…</p></div>

  const filtered = summary.filter(r => {
    const fMatch = !selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty)
    const yMatch = !selectedYear || String(r.fiscal_year) === String(selectedYear)
    return fMatch && yMatch
  })

  const totalAllocated = filtered.reduce((a, r) => a + (r.total_allocated || 0), 0)
  const totalConsumed = filtered.reduce((a, r) => a + (r.total_consumed || 0), 0)
  const avgExec = filtered.length ? (filtered.reduce((a, r) => a + (r.execution_rate || 0), 0) / filtered.length).toFixed(1) : '—'
  const avgCostPerStudent = filtered.length ? (filtered.reduce((a, r) => a + (r.cost_per_student || 0), 0) / filtered.length).toFixed(0) : '—'

  // Chart data
  const faculties = [...new Set(summary.map(r => r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'))]
  const years = [...new Set(summary.map(r => String(r.fiscal_year)))].sort()

  const execData = years.map(yr => {
    const obj = { year: yr }
    summary.filter(r => String(r.fiscal_year) === yr).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      obj[f] = r.execution_rate
    })
    return obj
  })

  const costData = years.map(yr => {
    const obj = { year: yr }
    summary.filter(r => String(r.fiscal_year) === yr).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      obj[f] = r.cost_per_student
    })
    return obj
  })

  const allocVsConsumed = summary
    .filter(r => !selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty))
    .map(r => ({
      faculty: r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown',
      year: r.fiscal_year,
      allocated: r.total_allocated,
      consumed: r.total_consumed,
    }))
    .filter(r => !selectedYear || String(r.year) === String(selectedYear))

  // Budget by dept
  const deptData = budgets
    .filter(r => !selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty))
    .map(r => ({
      dept: r.dim_department?.dept_name?.replace('Département ', '').substring(0, 20) || 'Unknown',
      allocated: r.allocated_amount,
      consumed: r.consumed_amount,
      rate: r.execution_rate,
    }))

  const budgetPie = [
    { name: 'Consumed', value: totalConsumed },
    { name: 'Remaining', value: Math.max(0, totalAllocated - totalConsumed) },
  ]

  return (
    <div>
      <div className="section-title">💰 Financial Health — Overview</div>

      <div className="kpi-grid">
        <KpiCard label="Total Budget Allocated" value={`${(totalAllocated / 1e6).toFixed(2)}M`} unit=" TND"
          color="var(--accent-blue)" icon="💰" badge={{ type: 'neutral', text: 'FY2024' }} />
        <KpiCard label="Total Consumed" value={`${(totalConsumed / 1e6).toFixed(2)}M`} unit=" TND"
          color="var(--accent-green)" icon="📊" />
        <KpiCard label="Budget Execution Rate" value={avgExec} unit="%"
          color="var(--accent-purple)" icon="⚡" badge={{ type: 'up', text: '↑ 1.2%' }} />
        <KpiCard label="Avg Cost / Student" value={avgCostPerStudent} unit=" TND"
          color="var(--accent-amber)" icon="🎓" />
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Budget Execution Rate</div><div className="chart-subtitle">% consumed vs allocated per faculty</div></div></div>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={execData} barGap={4}>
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
          <div className="chart-header"><div><div className="chart-title">Allocated vs Consumed</div><div className="chart-subtitle">TND by faculty (current filter)</div></div></div>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={allocVsConsumed} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="faculty" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} tickFormatter={v => `${(v / 1e6).toFixed(1)}M`} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="allocated" name="Allocated" fill="var(--accent-blue)" opacity={0.5} radius={[4, 4, 0, 0]} />
              <Bar dataKey="consumed" name="Consumed" fill="var(--accent-green)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Cost per Student Trend</div><div className="chart-subtitle">TND per enrolled student</div></div></div>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={costData}>
              <defs>
                {faculties.map((f, i) => (
                  <linearGradient key={f} id={`grad${i}`} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={COLORS[i]} stopOpacity={0.3} />
                    <stop offset="95%" stopColor={COLORS[i]} stopOpacity={0} />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {faculties.map((f, i) => (
                <Area key={f} type="monotone" dataKey={f} stroke={COLORS[i]} fill={`url(#grad${i})`} strokeWidth={2} />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Budget Utilization</div><div className="chart-subtitle">Overall consumed vs remaining</div></div></div>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 24 }}>
            <ResponsiveContainer width="60%" height={220}>
              <PieChart>
                <Pie data={budgetPie} cx="50%" cy="50%" innerRadius={55} outerRadius={80} paddingAngle={4} dataKey="value">
                  <Cell fill="var(--accent-green)" />
                  <Cell fill="rgba(255,255,255,0.06)" />
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
            <div>
              <p style={{ fontSize: 32, fontWeight: 800, color: 'var(--accent-green)' }}>{avgExec}%</p>
              <p style={{ fontSize: 12, color: 'var(--text-muted)' }}>Execution Rate</p>
              <p style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 8 }}>Target: 85%</p>
            </div>
          </div>
        </div>
      </div>

      <div className="section-title" style={{ marginTop: 8 }}>🏛️ Budget by Department</div>
      <div className="chart-card">
        <div className="chart-header"><div><div className="chart-title">Departmental Budget Breakdown</div><div className="chart-subtitle">Allocated vs Consumed by department</div></div></div>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={deptData} layout="vertical" barSize={14}>
            <CartesianGrid strokeDasharray="3 3" horizontal={false} />
            <XAxis type="number" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} tickFormatter={v => `${(v / 1e3).toFixed(0)}K`} />
            <YAxis type="category" dataKey="dept" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} width={140} />
            <Tooltip content={<CustomTooltip />} />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Bar dataKey="allocated" name="Allocated" fill="var(--accent-blue)" opacity={0.5} radius={[0, 4, 4, 0]} />
            <Bar dataKey="consumed" name="Consumed" fill="var(--accent-green)" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
