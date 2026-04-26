import { useApi } from '../api/useApi'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
const CT = { background:'#0a0e1a', border:'1px solid rgba(255,255,255,.1)', borderRadius:8 }

export default function Research() {
  const kpi   = useApi('/api/research/kpi-summary')
  const byYr  = useApi('/api/research/by-year')
  const pubs  = useApi('/api/research/publications')
  const kRow  = kpi.data?.[0] || {}

  return (
    <div>
      <div className="page-header">
        <h2>🔬 Research KPIs</h2>
        <p>Publications · Active projects · Funding secured · Patents</p>
      </div>
      <div className="kpi-grid">
        {[
          {label:'Publications',   value:kRow.publication_count ?? '—',     color:'#f59e0b'},
          {label:'Intl Pubs',      value:kRow.intl_pub_count ?? '—',        color:'#06b6d4'},
          {label:'Active Projects',value:kRow.active_projects ?? '—',       color:'#10b981'},
          {label:'Total Funding',  value:kRow.total_funding != null ? `${Number(kRow.total_funding).toLocaleString()} TND` : '—', color:'#7c3aed'},
          {label:'Patents Filed',  value:kRow.patents_filed ?? '—',         color:'#a78bfa'},
        ].map(c=>(
          <div className="kpi-card" key={c.label}>
            <div className="value" style={{color:c.color,fontSize:22}}>{c.value}</div>
            <div className="label">{c.label}</div>
          </div>
        ))}
      </div>

      <div className="chart-grid">
        <div className="chart-panel">
          <h3>📈 Publications by Year</h3>
          {byYr.loading ? <div className="loading"><div className="spinner"/></div> : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={byYr.data||[]}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,.06)" />
                <XAxis dataKey="publication_year" tick={{fill:'#94a3b8',fontSize:11}} />
                <YAxis tick={{fill:'#94a3b8',fontSize:11}} />
                <Tooltip contentStyle={CT} />
                <Legend />
                <Bar dataKey="count"      fill="#f59e0b" radius={[4,4,0,0]} name="Total" />
                <Bar dataKey="intl_count" fill="#06b6d4" radius={[4,4,0,0]} name="International" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="data-table-wrap">
        <h3>📝 Recent Publications</h3>
        {pubs.loading ? <div className="loading"><div className="spinner"/></div> : (
          <table className="data-table">
            <thead><tr><th>Year</th><th>Title</th><th>Type</th><th>Venue</th><th>Intl</th><th>Citations</th></tr></thead>
            <tbody>
              {(pubs.data||[]).slice(0,20).map((p,i)=>(
                <tr key={i}>
                  <td>{p.publication_year}</td>
                  <td style={{maxWidth:280,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{p.title}</td>
                  <td><span className="pill pill-amber">{p.pub_type?.replace('_',' ')}</span></td>
                  <td style={{color:'#94a3b8',fontSize:12}}>{p.journal_or_venue||'—'}</td>
                  <td><span className={`pill ${p.is_international?'pill-green':'pill-violet'}`}>{p.is_international?'Yes':'No'}</span></td>
                  <td>{p.citation_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
