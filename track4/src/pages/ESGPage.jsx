import { useState, useEffect } from 'react'
import { BarChart, Bar, LineChart, Line, AreaChart, Area, PieChart, Pie, Cell, RadarChart, Radar, PolarGrid, PolarAngleAxis, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { fetchEsgSummary, fetchEnergyTrend, fetchMobility } from '../lib/api'

const COLORS = ['#4f9cf9', '#34d399', '#f472b6']
const SUSTAINABLE_MODES = ['bus', 'metro', 'walking', 'cycling', 'car_shared']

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

export default function ESGPage({ selectedFaculty }) {
  const [esg, setEsg] = useState([])
  const [energy, setEnergy] = useState([])
  const [mobility, setMobility] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([fetchEsgSummary(), fetchEnergyTrend(), fetchMobility()])
      .then(([e, en, m]) => { setEsg(e); setEnergy(en); setMobility(m) })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-screen"><div className="spinner" /><p>Loading ESG KPIs…</p></div>

  const filtered = esg.filter(r => !selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty))
  const latestYear = Math.max(...esg.map(r => r.year))
  const latest = filtered.filter(r => r.year === latestYear)

  const totalCO2 = latest.reduce((a, r) => a + (r.total_co2_kg || 0), 0)
  const totalEnergy = latest.reduce((a, r) => a + (r.total_energy_kwh || 0), 0)
  const avgRecycling = latest.length ? (latest.reduce((a, r) => a + (r.recycling_rate || 0), 0) / latest.length).toFixed(1) : '—'
  const avgGreenCommute = latest.length ? (latest.reduce((a, r) => a + (r.green_commute_pct || 0), 0) / latest.length).toFixed(1) : '—'
  const avgAccessibility = latest.length ? (latest.reduce((a, r) => a + (r.accessibility_index || 0), 0) / latest.length).toFixed(1) : '—'

  // Sustainability composite score
  const compositeScore = latest.length
    ? ((parseFloat(avgGreenCommute) * 0.5 + parseFloat(avgRecycling) * 0.5)).toFixed(1)
    : '—'

  // Energy trend
  const energyByMonth = {}
  energy.forEach(r => {
    const month = r.month?.substring(0, 7) || 'Unknown'
    const faculty = r.dim_facility?.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
    if (!energyByMonth[month]) energyByMonth[month] = { month }
    energyByMonth[month][faculty] = (energyByMonth[month][faculty] || 0) + (r.total_kwh || 0)
    energyByMonth[month].co2 = (energyByMonth[month].co2 || 0) + (r.co2_kg || 0)
  })
  const energyData = Object.values(energyByMonth).sort((a, b) => a.month.localeCompare(b.month))

  // Mobility breakdown
  const mobileByMode = {}
  mobility.filter(r => !selectedFaculty || r.dim_faculty?.faculty_name?.includes(selectedFaculty))
    .forEach(r => {
      mobileByMode[r.transport_mode] = (mobileByMode[r.transport_mode] || 0) + (r.respondent_count || 0)
    })
  const mobileData = Object.entries(mobileByMode).map(([mode, count]) => ({
    mode,
    count,
    sustainable: SUSTAINABLE_MODES.includes(mode),
  })).sort((a, b) => b.count - a.count)

  const totalMobility = mobileData.reduce((a, r) => a + r.count, 0)
  const sustainableCount = mobileData.filter(r => r.sustainable).reduce((a, r) => a + r.count, 0)
  const sustainablePct = totalMobility ? ((sustainableCount / totalMobility) * 100).toFixed(1) : '0'

  // Radar data: per faculty
  const radarData = ['Green Commute %', 'Recycling Rate', 'Accessibility'].map(axis => {
    const obj = { axis }
    esg.filter(r => r.year === latestYear).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      if (axis === 'Green Commute %') obj[f] = r.green_commute_pct
      if (axis === 'Recycling Rate') obj[f] = r.recycling_rate
      if (axis === 'Accessibility') obj[f] = (r.accessibility_index || 0) * 10
    })
    return obj
  })

  const faculties = [...new Set(esg.map(r => r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'))]
  const years = [...new Set(esg.map(r => r.year))].sort()

  const co2Data = years.map(yr => {
    const obj = { year: yr }
    esg.filter(r => r.year === yr).forEach(r => {
      const f = r.dim_faculty?.faculty_name?.split(' - ')[0] || 'Unknown'
      obj[f] = r.total_co2_kg
    })
    return obj
  })

  return (
    <div>
      <div className="section-title">🌱 ESG & Sustainability — Overview</div>

      <div className="kpi-grid">
        <KpiCard label="Carbon Footprint" value={`${(totalCO2 / 1e3).toFixed(0)}K`} unit=" kg CO₂"
          color="var(--accent-red)" icon="🌍" badge={{ type: 'down', text: '↓ 5.8%' }} />
        <KpiCard label="Energy Consumed" value={`${(totalEnergy / 1e3).toFixed(0)}K`} unit=" kWh"
          color="var(--accent-amber)" icon="⚡" badge={{ type: 'down', text: '↓ 4.2%' }} />
        <KpiCard label="Recycling Rate" value={avgRecycling} unit="%"
          color="var(--accent-green)" icon="♻️" badge={{ type: 'up', text: '↑ 3.5%' }} />
        <KpiCard label="Green Commute %" value={avgGreenCommute} unit="%"
          color="var(--accent-cyan)" icon="🚌" badge={{ type: 'up', text: '↑ 2.3%' }} />
        <KpiCard label="Accessibility Index" value={avgAccessibility} unit="/10"
          color="var(--accent-purple)" icon="♿" />
        <KpiCard label="Sustainability Score" value={compositeScore} unit="/100"
          color="var(--accent-green)" icon="🏅" badge={{ type: 'up', text: '↑ Best' }} sub="(Green+Recycling)/2" />
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">CO₂ Emissions Trend</div><div className="chart-subtitle">kg CO₂ per faculty per year</div></div></div>
          <ResponsiveContainer width="100%" height={240}>
            <AreaChart data={co2Data}>
              <defs>
                {faculties.map((f, i) => (
                  <linearGradient key={f} id={`esgGrad${i}`} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={COLORS[i]} stopOpacity={0.3} />
                    <stop offset="95%" stopColor={COLORS[i]} stopOpacity={0} />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} tickFormatter={v => `${(v / 1e3).toFixed(0)}K`} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {faculties.map((f, i) => (
                <Area key={f} type="monotone" dataKey={f} stroke={COLORS[i]} fill={`url(#esgGrad${i})`} strokeWidth={2} />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Transport Mode Distribution</div><div className="chart-subtitle">Students & Staff — survey 2024</div></div></div>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={mobileData} layout="vertical" barSize={16}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              <YAxis type="category" dataKey="mode" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} width={80} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                {mobileData.map((entry, i) => (
                  <Cell key={i} fill={entry.sustainable ? 'var(--accent-green)' : 'var(--accent-red)'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="chart-grid chart-grid-2">
        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">ESG Radar — Faculty Comparison</div><div className="chart-subtitle">Green Commute, Recycling, Accessibility (%)</div></div></div>
          <ResponsiveContainer width="100%" height={240}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="var(--border)" />
              <PolarAngleAxis dataKey="axis" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
              {faculties.map((f, i) => (
                <Radar key={f} name={f} dataKey={f} stroke={COLORS[i]} fill={COLORS[i]} fillOpacity={0.15} strokeWidth={2} />
              ))}
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Tooltip content={<CustomTooltip />} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-card">
          <div className="chart-header"><div><div className="chart-title">Energy Consumption by Month</div><div className="chart-subtitle">Total kWh across all facilities</div></div></div>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={energyData} barSize={18}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="month" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} tickFormatter={v => `${(v / 1e3).toFixed(0)}K`} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="co2" name="CO₂ (kg)" fill="var(--accent-red)" radius={[4, 4, 0, 0]} opacity={0.6} />
              {faculties.map((f, i) => <Bar key={f} dataKey={f} name={`${f} kWh`} fill={COLORS[i]} radius={[4, 4, 0, 0]} />)}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 20, marginTop: 4 }}>
        <p style={{ fontSize: 13, fontWeight: 600, marginBottom: 12 }}>🚌 Sustainable Mobility Breakdown</p>
        <div style={{ display: 'flex', alignItems: 'center', gap: 24 }}>
          <div style={{ fontSize: 48, fontWeight: 800, color: 'var(--accent-green)' }}>{sustainablePct}%</div>
          <div>
            <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{sustainableCount} out of {totalMobility} respondents use sustainable transport</p>
            <p style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>Green modes: bus, metro, walking, cycling, carpooling</p>
          </div>
        </div>
      </div>
    </div>
  )
}
