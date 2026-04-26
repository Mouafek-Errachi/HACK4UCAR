import { useApi } from '../api/useApi'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts'

const CT = { background:'#0a0e1a', border:'1px solid rgba(255,255,255,.1)', borderRadius:8 }
const COLORS = ['#7c3aed','#06b6d4','#10b981','#f59e0b','#ef4444']

export default function HR() {
  const kpi     = useApi('/api/hr/kpi-summary')
  const head    = useApi('/api/hr/headcount')
  const abs     = useApi('/api/hr/absenteeism')
  const staff   = useApi('/api/hr/staff')

  const kRow = kpi.data?.[0] || {}

  return (
    <div>
      <div className="page-header">
        <h2>👥 Human Resources KPIs</h2>
        <p>Headcount · Absenteeism · Training · Teaching load</p>
      </div>

      <div className="kpi-grid">
        {[
          {label:'Teaching Staff',    value:kRow.teaching_headcount ?? '—', color:'#7c3aed'},
          {label:'Admin Staff',       value:kRow.admin_headcount ?? '—',    color:'#06b6d4'},
          {label:'Total Headcount',   value:kRow.total_headcount ?? '—',    color:'#10b981'},
          {label:'Absenteeism Rate',  value:kRow.absenteeism_rate != null ? `${kRow.absenteeism_rate}%` : '—', color:'#ef4444'},
          {label:'Avg Training Hrs',  value:kRow.avg_training_hrs ?? '—',   color:'#f59e0b'},
        ].map(c => (
          <div className="kpi-card" key={c.label}>
            <div className="value" style={{color:c.color}}>{c.value}</div>
            <div className="label">{c.label}</div>
          </div>
        ))}
      </div>

      <div className="chart-grid">
        <div className="chart-panel">
          <h3>📊 Staff by Role</h3>
          {head.loading ? <div className="loading"><div className="spinner"/></div> : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={head.data||[]} dataKey="count" nameKey="role_type" cx="50%" cy="50%" outerRadius={80} label={({name,percent})=>`${name} ${(percent*100).toFixed(0)}%`}>
                  {(head.data||[]).map((_,i)=><Cell key={i} fill={COLORS[i%COLORS.length]}/>)}
                </Pie>
                <Tooltip contentStyle={CT} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="chart-panel">
          <h3>📉 Monthly Absenteeism Rate (%)</h3>
          {abs.loading ? <div className="loading"><div className="spinner"/></div> : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={(abs.data||[]).slice(-12)}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,.06)" />
                <XAxis dataKey="month" tick={{fill:'#94a3b8',fontSize:10}} tickFormatter={v=>v?.slice(0,7)} />
                <YAxis tick={{fill:'#94a3b8',fontSize:11}} unit="%" />
                <Tooltip contentStyle={CT} />
                <Bar dataKey="avg_rate" fill="#ef4444" radius={[4,4,0,0]} name="Absent Rate %" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="data-table-wrap">
        <h3>👤 Staff Directory</h3>
        {staff.loading ? <div className="loading"><div className="spinner"/></div> : (
          <table className="data-table">
            <thead><tr><th>Code</th><th>Name</th><th>Role</th><th>Contract</th><th>Department</th><th>Grade</th><th>Active</th></tr></thead>
            <tbody>
              {(staff.data||[]).slice(0,25).map((s,i)=>(
                <tr key={i}>
                  <td style={{fontFamily:'monospace',color:'#67e8f9'}}>{s.staff_code}</td>
                  <td style={{fontWeight:500}}>{s.full_name}</td>
                  <td><span className="pill pill-violet">{s.role_type}</span></td>
                  <td>{s.contract_type}</td>
                  <td>{s.dept_name||'—'}</td>
                  <td>{s.grade||'—'}</td>
                  <td><span className={`pill ${s.is_active?'pill-green':'pill-red'}`}>{s.is_active?'Active':'Inactive'}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
