import { useApi } from '../api/useApi'
export default function Employment() {
  const kpi = useApi('/api/employment/kpi-summary')
  const kRow = kpi.data?.[0] || {}
  return (
    <div>
      <div className="page-header"><h2>💼 Employment KPIs</h2><p>Employability rate · Time to hire · Field match rate</p></div>
      <div className="kpi-grid">
        {[
          {label:'Employability Rate',    value:kRow.employability_rate != null ? `${kRow.employability_rate}%` : '—', color:'#10b981'},
          {label:'Avg Days to Hire',      value:kRow.avg_days_to_hire ?? '—',   color:'#f59e0b'},
          {label:'National Partner Rate', value:kRow.national_partner_rate != null ? `${kRow.national_partner_rate}%` : '—', color:'#7c3aed'},
          {label:'Intl Partner Rate',     value:kRow.intl_partner_rate != null ? `${kRow.intl_partner_rate}%` : '—',    color:'#06b6d4'},
          {label:'Field Match Rate',      value:kRow.field_match_rate != null ? `${kRow.field_match_rate}%` : '—',      color:'#a78bfa'},
        ].map(c=>(
          <div className="kpi-card" key={c.label}>
            <div className="value" style={{color:c.color,fontSize:22}}>{c.value}</div>
            <div className="label">{c.label}</div>
          </div>
        ))}
      </div>
      <div className="data-table-wrap" style={{maxWidth:600}}>
        <h3>ℹ️ Employment Data Status</h3>
        <div style={{padding:'20px',color:'#94a3b8',fontSize:13}}>
          Employment outcome surveys can be ingested via Excel files with graduate survey data.
          The <code style={{color:'#67e8f9'}}>fact_employment_outcome</code> and <code style={{color:'#67e8f9'}}>dim_graduate</code> tables are ready.
        </div>
      </div>
    </div>
  )
}
