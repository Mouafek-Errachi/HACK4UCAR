import { useApi } from '../api/useApi'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

const CT = { background:'#0a0e1a', border:'1px solid rgba(255,255,255,.1)', borderRadius:8 }

export default function Finance() {
  const kpi  = useApi('/api/finance/kpi-summary')
  const dept = useApi('/api/finance/by-department')
  const bud  = useApi('/api/finance/budget')
  const kRow = kpi.data?.[0] || {}

  return (
    <div>
      <div className="page-header">
        <h2>💰 Finance KPIs</h2>
        <p>Budget allocation · Execution rate · Cost per student · Dept breakdown</p>
      </div>

      <div className="kpi-grid">
        {[
          {label:'Total Allocated (TND)', value: kRow.total_allocated != null ? Number(kRow.total_allocated).toLocaleString() : '—', color:'#10b981'},
          {label:'Total Consumed (TND)',  value: kRow.total_consumed != null ? Number(kRow.total_consumed).toLocaleString() : '—',  color:'#f59e0b'},
          {label:'Execution Rate',        value: kRow.execution_rate != null ? `${kRow.execution_rate}%` : '—', color:'#7c3aed'},
          {label:'Cost / Student',        value: kRow.cost_per_student ?? '—', color:'#06b6d4'},
        ].map(c=>(
          <div className="kpi-card" key={c.label}>
            <div className="value" style={{color:c.color,fontSize:22}}>{c.value}</div>
            <div className="label">{c.label}</div>
          </div>
        ))}
      </div>

      <div className="chart-grid">
        <div className="chart-panel">
          <h3>🏛️ Budget by Department</h3>
          {dept.loading ? <div className="loading"><div className="spinner"/></div> : (
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={dept.data||[]} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,.06)" />
                <XAxis type="number" tick={{fill:'#94a3b8',fontSize:10}} tickFormatter={v=>`${(v/1000).toFixed(0)}k`} />
                <YAxis type="category" dataKey="dept_name" tick={{fill:'#94a3b8',fontSize:11}} width={100} />
                <Tooltip contentStyle={CT} formatter={v=>`${Number(v).toLocaleString()} TND`} />
                <Bar dataKey="total_allocated" fill="#7c3aed" radius={[0,4,4,0]} name="Allocated" />
                <Bar dataKey="total_consumed"  fill="#10b981" radius={[0,4,4,0]} name="Consumed" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="chart-panel">
          <h3>📊 Execution Rate by Department</h3>
          {dept.loading ? <div className="loading"><div className="spinner"/></div> : (
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={dept.data||[]}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,.06)" />
                <XAxis dataKey="dept_name" tick={{fill:'#94a3b8',fontSize:10}} />
                <YAxis tick={{fill:'#94a3b8',fontSize:11}} unit="%" domain={[0,100]} />
                <Tooltip contentStyle={CT} formatter={v=>`${v}%`} />
                <Bar dataKey="rate" fill="#f59e0b" radius={[4,4,0,0]} name="Execution %" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="data-table-wrap">
        <h3>📋 Budget Lines</h3>
        {bud.loading ? <div className="loading"><div className="spinner"/></div> : (
          <table className="data-table">
            <thead><tr><th>Dept</th><th>Category</th><th>Type</th><th>Allocated</th><th>Consumed</th><th>Rate</th></tr></thead>
            <tbody>
              {(bud.data||[]).slice(0,20).map((b,i)=>(
                <tr key={i}>
                  <td>{b.dept_name}</td>
                  <td>{b.category_name}</td>
                  <td><span className="pill pill-cyan">{b.category_type}</span></td>
                  <td>{Number(b.allocated_amount).toLocaleString()} TND</td>
                  <td>{Number(b.consumed_amount).toLocaleString()} TND</td>
                  <td>
                    <span className={`pill ${b.execution_rate>90?'pill-red':b.execution_rate>70?'pill-amber':'pill-green'}`}>
                      {b.execution_rate}%
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
