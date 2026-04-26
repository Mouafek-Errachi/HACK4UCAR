import { useApi } from '../api/useApi'
export default function ESG() {
  const kpi = useApi('/api/esg/kpi-summary')
  const kRow = kpi.data?.[0] || {}
  return (
    <div>
      <div className="page-header"><h2>🌱 ESG / CSR KPIs</h2><p>Energy · Carbon footprint · Recycling · Sustainable mobility</p></div>
      <div className="kpi-grid">
        {[
          {label:'Total Energy (kWh)',  value:kRow.total_energy_kwh ?? '—',   color:'#f59e0b'},
          {label:'CO₂ Emissions (kg)',  value:kRow.total_co2_kg ?? '—',        color:'#ef4444'},
          {label:'Recycling Rate',      value:kRow.recycling_rate != null ? `${kRow.recycling_rate}%` : '—', color:'#10b981'},
          {label:'Green Commute %',     value:kRow.green_commute_pct != null ? `${kRow.green_commute_pct}%` : '—', color:'#34d399'},
          {label:'Accessibility Index', value:kRow.accessibility_index ?? '—', color:'#06b6d4'},
        ].map(c=>(
          <div className="kpi-card" key={c.label}>
            <div className="value" style={{color:c.color,fontSize:20}}>{c.value}</div>
            <div className="label">{c.label}</div>
          </div>
        ))}
      </div>
      <div className="data-table-wrap" style={{maxWidth:600}}>
        <h3>ℹ️ ESG Data Status</h3>
        <div style={{padding:'20px',color:'#94a3b8',fontSize:13}}>
          ESG data (energy, waste, mobility) can be populated by running the ingestion pipeline 
          with Excel/CSV files containing monthly facility readings. 
          Stub mappers for ESG domain are ready to extend in <code style={{color:'#67e8f9'}}>agents/mappers/other_mappers.py</code>.
        </div>
      </div>
    </div>
  )
}
