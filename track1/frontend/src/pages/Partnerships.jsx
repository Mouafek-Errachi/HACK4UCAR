import { useApi } from '../api/useApi'
export default function Partnerships() {
  const kpi  = useApi('/api/partnerships/kpi-summary')
  const nets = useApi('/api/partnerships/networks')
  const kRow = kpi.data?.[0] || {}
  return (
    <div>
      <div className="page-header"><h2>🌍 Partnerships KPIs</h2><p>Active agreements · Student mobility · International projects</p></div>
      <div className="kpi-grid">
        {[
          {label:'Active Agreements', value:kRow.active_agreements ?? '—', color:'#06b6d4'},
          {label:'Students Outgoing', value:kRow.students_outgoing ?? '—', color:'#7c3aed'},
          {label:'Students Incoming', value:kRow.students_incoming ?? '—', color:'#10b981'},
          {label:'Intl Projects',     value:kRow.intl_projects ?? '—',     color:'#f59e0b'},
          {label:'Network Size',      value:kRow.network_size ?? '—',      color:'#a78bfa'},
        ].map(c=>(
          <div className="kpi-card" key={c.label}>
            <div className="value" style={{color:c.color,fontSize:22}}>{c.value}</div>
            <div className="label">{c.label}</div>
          </div>
        ))}
      </div>
      {nets.data?.length > 0 && (
        <div className="data-table-wrap">
          <h3>🌐 Academic Networks</h3>
          <table className="data-table">
            <thead><tr><th>Network</th><th>Type</th><th>Since</th><th>Active</th></tr></thead>
            <tbody>
              {nets.data.map((n,i)=>(
                <tr key={i}>
                  <td style={{fontWeight:500}}>{n.network_name}</td>
                  <td>{n.network_type||'—'}</td>
                  <td>{n.membership_start||'—'}</td>
                  <td><span className={`pill ${n.is_active?'pill-green':'pill-red'}`}>{n.is_active?'Active':'Inactive'}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
