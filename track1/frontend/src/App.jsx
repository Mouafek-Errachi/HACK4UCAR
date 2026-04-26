import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import {
  LayoutDashboard, GraduationCap, Users, DollarSign, Upload,
  FlaskConical, Leaf, Building2, Briefcase, Globe
} from 'lucide-react'
import Dashboard      from './pages/Dashboard'
import Ingest         from './pages/Ingest'
import Academic       from './pages/Academic'
import HR             from './pages/HR'
import Finance        from './pages/Finance'
import Research       from './pages/Research'
import ESG            from './pages/ESG'
import Infrastructure from './pages/Infrastructure'
import Employment     from './pages/Employment'
import Partnerships   from './pages/Partnerships'

const NAV = [
  { to: '/',               icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/ingest',         icon: Upload,          label: 'Data Ingest' },
  { to: '/academic',       icon: GraduationCap,   label: 'Academic' },
  { to: '/hr',             icon: Users,            label: 'Human Resources' },
  { to: '/finance',        icon: DollarSign,       label: 'Finance' },
  { to: '/research',       icon: FlaskConical,     label: 'Research' },
  { to: '/esg',            icon: Leaf,             label: 'ESG / CSR' },
  { to: '/infrastructure', icon: Building2,        label: 'Infrastructure' },
  { to: '/employment',     icon: Briefcase,        label: 'Employment' },
  { to: '/partnerships',   icon: Globe,            label: 'Partnerships' },
]

export default function App() {
  return (
    <BrowserRouter>
      <div className="layout">
        <aside className="sidebar">
          <div className="sidebar-logo">
            <h1>🎓 KPI Intelligence</h1>
            <p>FSTT — Tunis</p>
          </div>
          <span className="nav-section">Navigation</span>
          {NAV.map(({ to, icon: Icon, label }) => (
            <NavLink key={to} to={to} end={to==='/'} className={({ isActive }) => `nav-item${isActive?' active':''}`}>
              <Icon /> {label}
            </NavLink>
          ))}
        </aside>
        <main className="main-content">
          <Routes>
            <Route path="/"               element={<Dashboard />} />
            <Route path="/ingest"         element={<Ingest />} />
            <Route path="/academic"       element={<Academic />} />
            <Route path="/hr"             element={<HR />} />
            <Route path="/finance"        element={<Finance />} />
            <Route path="/research"       element={<Research />} />
            <Route path="/esg"            element={<ESG />} />
            <Route path="/infrastructure" element={<Infrastructure />} />
            <Route path="/employment"     element={<Employment />} />
            <Route path="/partnerships"   element={<Partnerships />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
