import { useEffect, useState } from 'react'
import axios from 'axios'
import {
  GraduationCap, Users, DollarSign, FlaskConical,
  Leaf, Building2, Briefcase, Globe, Database
} from 'lucide-react'
import {
  AreaChart, Area, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts'

const DOMAIN_CARDS = [
  { label:'Students',     key:'dim_student',    icon:GraduationCap, color:'#7c3aed' },
  { label:'Staff',        key:'dim_staff',      icon:Users,         color:'#06b6d4' },
  { label:'Grade Records',key:'fact_grades',    icon:Database,      color:'#f59e0b' },
  { label:'Enrollments',  key:'fact_enrollment',icon:GraduationCap, color:'#10b981' },
  { label:'Publications', key:'fact_publication',icon:FlaskConical, color:'#a78bfa' },
  { label:'Budget Lines', key:'fact_budget',    icon:DollarSign,    color:'#67e8f9' },
]

const DOMAINS = [
  { label:'Academic',icon:'🎓',color:'#7c3aed',desc:'Success & attendance rates'},
  { label:'HR',icon:'👥',color:'#06b6d4',desc:'Headcount & absenteeism'},
  { label:'Finance',icon:'💰',color:'#10b981',desc:'Budget execution'},
  { label:'Research',icon:'🔬',color:'#f59e0b',desc:'Publications & funding'},
  { label:'ESG',icon:'🌱',color:'#34d399',desc:'Energy & sustainability'},
  { label:'Infra',icon:'🏛️',color:'#a78bfa',desc:'Rooms & equipment'},
  { label:'Employment',icon:'💼',color:'#fb923c',desc:'Employability rate'},
  { label:'Partnerships',icon:'🌍',color:'#67e8f9',desc:'Active agreements'},
]

export default function Dashboard() {
  const [counts, setCounts] = useState({})
  const [grades, setGrades] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      axios.get('/api/overview'),
      axios.get('/api/academic/grades?limit=200'),
    ]).then(([ov, gr]) => {
      setCounts(ov.data)
      // aggregate grades by year
      const byYear = {}
      ;(gr.data || []).forEach(g => {
        const y = g.academic_year || '2024-2025'
        if (!byYear[y]) byYear[y] = { year:y, avg:0, n:0, pass:0 }
        if (g.overall_score) { byYear[y].avg += +g.overall_score; byYear[y].n++ }
        if (g.is_pass) byYear[y].pass++
      })
      setGrades(Object.values(byYear).map(r => ({
        year: r.year,
        avg_grade: r.n ? +(r.avg/r.n).toFixed(1) : 0,
        pass_count: r.pass,
      })))
    }).catch(() => {}).finally(() => setLoading(false))
  }, [])

  return (
    <div>
      <div className="page-header">
        <h2>🏛️ KPI Intelligence Dashboard <span className="badge">LIVE</span></h2>
        <p>Faculté des Sciences et Technologies de Tunis — All 8 domains</p>
      </div>

      {/* Count cards */}
      <div className="kpi-grid">
        {DOMAIN_CARDS.map(c => {
          const Icon = c.icon
          return (
            <div className="kpi-card" key={c.key}>
              <div className="icon" style={{background:`${c.color}22`}}>
                <Icon size={18} color={c.color} />
              </div>
              <div className="value" style={{color:c.color}}>
                {loading ? '…' : (counts[c.key] ?? 0).toLocaleString()}
              </div>
              <div className="label">{c.label}</div>
            </div>
          )
        })}
      </div>

      {/* Charts */}
      <div className="chart-grid">
        <div className="chart-panel">
          <h3>📊 Average Grade by Academic Year</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={grades} margin={{top:5,right:10,bottom:5,left:0}}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,.06)" />
              <XAxis dataKey="year" tick={{fill:'#94a3b8',fontSize:11}} />
              <YAxis tick={{fill:'#94a3b8',fontSize:11}} domain={[0,20]} />
              <Tooltip contentStyle={{background:'#0a0e1a',border:'1px solid rgba(255,255,255,.1)',borderRadius:8}} />
              <Bar dataKey="avg_grade" fill="#7c3aed" radius={[4,4,0,0]} name="Avg Grade" />
              <Bar dataKey="pass_count" fill="#10b981" radius={[4,4,0,0]} name="Passed" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-panel">
          <h3>🌐 Domain Coverage</h3>
          <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:10,marginTop:8}}>
            {DOMAINS.map(d => (
              <div key={d.label} style={{
                background:'rgba(255,255,255,.03)', borderRadius:10, padding:'10px 14px',
                border:`1px solid ${d.color}33`, display:'flex', alignItems:'center', gap:10,
              }}>
                <span style={{fontSize:20}}>{d.icon}</span>
                <div>
                  <div style={{fontWeight:600, fontSize:13, color:d.color}}>{d.label}</div>
                  <div style={{fontSize:11, color:'#64748b'}}>{d.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Pipeline status */}
      <div className="data-table-wrap">
        <h3>⚡ Agent Pipeline Architecture</h3>
        <table className="data-table">
          <thead>
            <tr><th>Layer</th><th>Agent</th><th>Technology</th><th>Input</th><th>Output</th></tr>
          </thead>
          <tbody>
            {[
              ['1', 'PDF Agent',         'pdfplumber',            'PDF reports',       'Extraction JSON'],
              ['1', 'Excel Agent',        'pandas / openpyxl',     'Excel / CSV',       'Extraction JSON'],
              ['1', 'Vision Agent',       'Claude API / Tesseract','Images / scans',    'Extraction JSON'],
              ['2', 'Orchestrator',       'Custom router',         'Extraction JSONs',  'Mapped rows'],
              ['3', 'Domain Mappers (8)', 'Python / Pydantic',     'Mapped rows',       'Typed records'],
              ['4', 'Validator',          'Pydantic v2',           'Typed records',     'Valid + rejected'],
              ['5', 'DB Writer',          'SQLAlchemy / psycopg2', 'Valid records',     'PostgreSQL UPSERT'],
            ].map(([l, a, t, i, o]) => (
              <tr key={a}>
                <td><span className="pill pill-violet">L{l}</span></td>
                <td style={{fontWeight:600}}>{a}</td>
                <td style={{color:'#67e8f9',fontFamily:'monospace'}}>{t}</td>
                <td style={{color:'#94a3b8'}}>{i}</td>
                <td style={{color:'#34d399'}}>{o}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
