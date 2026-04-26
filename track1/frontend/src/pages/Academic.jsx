import { useApi } from '../api/useApi'
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'

const CT = { background:'#0a0e1a', border:'1px solid rgba(255,255,255,.1)', borderRadius:8 }
const PILL = { enrolled:'pill-cyan', completed_year:'pill-green', dropped_out:'pill-red', graduated:'pill-violet', on_leave:'pill-amber', transferred:'pill-amber' }

export default function Academic() {
  const kpi   = useApi('/api/academic/kpi-summary')
  const enroll= useApi('/api/academic/enrollment')
  const att   = useApi('/api/academic/attendance-rate')
  const studs = useApi('/api/academic/students')

  const kRow = kpi.data?.[0] || {}

  return (
    <div>
      <div className="page-header">
        <h2>🎓 Academic KPIs</h2>
        <p>Success rates · Attendance · Dropout · Grade repetition</p>
      </div>

      <div className="kpi-grid">
        {[
          {label:'Total Students',  value: kRow.total_students ?? '—',    color:'#7c3aed'},
          {label:'Success Rate',    value: kRow.success_rate != null ? `${kRow.success_rate}%` : '—', color:'#10b981'},
          {label:'Attendance Rate', value: kRow.attendance_rate != null ? `${kRow.attendance_rate}%` : '—', color:'#06b6d4'},
          {label:'Dropout Rate',    value: kRow.dropout_rate != null ? `${kRow.dropout_rate}%` : '—', color:'#ef4444'},
          {label:'Avg Grade /20',   value: kRow.avg_grade ?? '—', color:'#f59e0b'},
          {label:'Repetition Rate', value: kRow.repetition_rate != null ? `${kRow.repetition_rate}%` : '—', color:'#a78bfa'},
        ].map(c => (
          <div className="kpi-card" key={c.label}>
            <div className="value" style={{color:c.color}}>{c.value}</div>
            <div className="label">{c.label}</div>
          </div>
        ))}
      </div>

      <div className="chart-grid">
        <div className="chart-panel">
          <h3>📈 Attendance Rate by Year</h3>
          {att.loading ? <div className="loading"><div className="spinner"/></div> : (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={att.data || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,.06)" />
                <XAxis dataKey="academic_year" tick={{fill:'#94a3b8',fontSize:11}} />
                <YAxis tick={{fill:'#94a3b8',fontSize:11}} domain={[0,100]} unit="%" />
                <Tooltip contentStyle={CT} />
                <Line type="monotone" dataKey="rate" stroke="#06b6d4" strokeWidth={2} dot={{fill:'#06b6d4'}} name="Attendance %" />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="chart-panel">
          <h3>📊 Enrollment Status Distribution</h3>
          {enroll.loading ? <div className="loading"><div className="spinner"/></div> : (() => {
            const cnt = {}
            ;(enroll.data||[]).forEach(r => { cnt[r.status] = (cnt[r.status]||0)+1 })
            const data = Object.entries(cnt).map(([k,v])=>({status:k,count:v}))
            return (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,.06)" />
                  <XAxis dataKey="status" tick={{fill:'#94a3b8',fontSize:10}} />
                  <YAxis tick={{fill:'#94a3b8',fontSize:11}} />
                  <Tooltip contentStyle={CT} />
                  <Bar dataKey="count" fill="#7c3aed" radius={[4,4,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            )
          })()}
        </div>
      </div>

      <div className="data-table-wrap">
        <h3>👨‍🎓 Students</h3>
        {studs.loading ? <div className="loading"><div className="spinner"/></div> : (
          <table className="data-table">
            <thead><tr><th>Code</th><th>Name</th><th>Program</th><th>Level</th><th>Cohort</th><th>Status</th></tr></thead>
            <tbody>
              {(studs.data||[]).slice(0,30).map((s,i) => (
                <tr key={i}>
                  <td style={{fontFamily:'monospace',color:'#67e8f9'}}>{s.student_code}</td>
                  <td style={{fontWeight:500}}>{s.full_name}</td>
                  <td>{s.program_name}</td>
                  <td>{s.degree_level}</td>
                  <td>{s.cohort_year}</td>
                  <td><span className={`pill ${PILL[s.enrollment_status]||'pill-violet'}`}>{s.enrollment_status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
