import { supabase } from '../lib/supabase.js'

// ── Helper: get faculty short name ─────────────────────────
function shortName(fullName) {
  return fullName?.split(' - ')[0] || fullName || 'Unknown'
}

// ── ACADEMIC KPIs ──────────────────────────────────────────
export async function computeAcademicKPIs(facultyId) {
  const { data: summary } = await supabase
    .from('kpi_academic_summary')
    .select('*, dim_faculty(faculty_name)')
    .eq(facultyId ? 'faculty_id' : 'faculty_id', facultyId || undefined)
    .order('academic_year', { ascending: true })

  const query = supabase.from('kpi_academic_summary').select('*, dim_faculty(faculty_name)').order('academic_year', { ascending: true })
  if (facultyId) query.eq('faculty_id', facultyId)
  const { data, error } = await query
  if (error) throw error

  // Compute year-over-year trends
  const byFaculty = {}
  data.forEach(r => {
    const fname = shortName(r.dim_faculty?.faculty_name)
    if (!byFaculty[fname]) byFaculty[fname] = []
    byFaculty[fname].push(r)
  })

  const trends = {}
  Object.entries(byFaculty).forEach(([faculty, records]) => {
    records.sort((a, b) => a.academic_year.localeCompare(b.academic_year))
    if (records.length >= 2) {
      const prev = records[records.length - 2]
      const curr = records[records.length - 1]
      trends[faculty] = {
        success_rate_delta: +(curr.success_rate - prev.success_rate).toFixed(2),
        dropout_rate_delta: +(curr.dropout_rate - prev.dropout_rate).toFixed(2),
        attendance_rate_delta: +(curr.attendance_rate - prev.attendance_rate).toFixed(2),
        avg_grade_delta: +(curr.avg_grade - prev.avg_grade).toFixed(2),
        progression_rate_delta: +(curr.progression_rate - prev.progression_rate).toFixed(2),
      }
    }
  })

  return { data, trends, latest_year: data[data.length - 1]?.academic_year }
}

// ── FINANCE KPIs ───────────────────────────────────────────
export async function computeFinanceKPIs(facultyId) {
  const query = supabase.from('kpi_finance_summary').select('*, dim_faculty(faculty_name)').order('fiscal_year', { ascending: true })
  if (facultyId) query.eq('faculty_id', facultyId)
  const { data, error } = await query
  if (error) throw error

  const byFaculty = {}
  data.forEach(r => {
    const fname = shortName(r.dim_faculty?.faculty_name)
    if (!byFaculty[fname]) byFaculty[fname] = []
    byFaculty[fname].push(r)
  })

  const trends = {}
  Object.entries(byFaculty).forEach(([faculty, records]) => {
    records.sort((a, b) => a.fiscal_year - b.fiscal_year)
    if (records.length >= 2) {
      const prev = records[records.length - 2]
      const curr = records[records.length - 1]
      trends[faculty] = {
        execution_rate_delta: +(curr.execution_rate - prev.execution_rate).toFixed(2),
        cost_per_student_delta: +(curr.cost_per_student - prev.cost_per_student).toFixed(2),
        budget_growth_pct: prev.total_allocated > 0 ? +(((curr.total_allocated - prev.total_allocated) / prev.total_allocated) * 100).toFixed(2) : 0,
      }
    }
  })

  return { data, trends }
}

// ── ESG KPIs ───────────────────────────────────────────────
export async function computeEsgKPIs(facultyId) {
  const query = supabase.from('kpi_esg_summary').select('*, dim_faculty(faculty_name)').order('year', { ascending: true })
  if (facultyId) query.eq('faculty_id', facultyId)
  const { data, error } = await query
  if (error) throw error

  // Compute sustainability composite score
  const enriched = data.map(r => ({
    ...r,
    faculty_short: shortName(r.dim_faculty?.faculty_name),
    sustainability_score: +((r.green_commute_pct * 0.4 + r.recycling_rate * 0.4 + (r.accessibility_index || 0) * 10 * 0.2)).toFixed(2),
    co2_per_student: r.total_students > 0 ? +(r.total_co2_kg / r.total_students).toFixed(2) : null,
  }))

  return { data: enriched }
}

// ── HR KPIs ────────────────────────────────────────────────
export async function computeHrKPIs(facultyId) {
  const query = supabase.from('kpi_hr_summary').select('*, dim_faculty(faculty_name)').order('academic_year', { ascending: true })
  if (facultyId) query.eq('faculty_id', facultyId)
  const { data, error } = await query
  if (error) throw error

  const enriched = data.map(r => ({
    ...r,
    faculty_short: shortName(r.dim_faculty?.faculty_name),
    student_staff_ratio: r.total_headcount > 0 ? +(r.total_students / r.total_headcount).toFixed(1) : null,
    teaching_pct: r.total_headcount > 0 ? +((r.teaching_headcount / r.total_headcount) * 100).toFixed(1) : null,
  }))

  return { data: enriched }
}

// ── RESEARCH KPIs ──────────────────────────────────────────
export async function computeResearchKPIs(facultyId) {
  const query = supabase.from('kpi_research_summary').select('*, dim_faculty(faculty_name)').order('year', { ascending: true })
  if (facultyId) query.eq('faculty_id', facultyId)
  const { data, error } = await query
  if (error) throw error

  const enriched = data.map(r => ({
    ...r,
    faculty_short: shortName(r.dim_faculty?.faculty_name),
    intl_pub_ratio: r.publication_count > 0 ? +((r.intl_pub_count / r.publication_count) * 100).toFixed(1) : 0,
    funding_per_project: r.active_projects > 0 ? +(r.total_funding / r.active_projects).toFixed(0) : 0,
  }))

  return { data: enriched }
}

// ── PARTNERSHIP KPIs ───────────────────────────────────────
export async function computePartnershipKPIs(facultyId) {
  const query = supabase.from('kpi_partnership_summary').select('*, dim_faculty(faculty_name)').order('academic_year', { ascending: true })
  if (facultyId) query.eq('faculty_id', facultyId)
  const { data, error } = await query
  if (error) throw error

  const enriched = data.map(r => ({
    ...r,
    faculty_short: shortName(r.dim_faculty?.faculty_name),
    mobility_balance: (r.students_outgoing || 0) - (r.students_incoming || 0),
  }))

  return { data: enriched }
}

// ── OVERVIEW — Cross-faculty snapshot ──────────────────────
export async function computeOverview() {
  const [academic, finance, esg, hr, research, partnerships] = await Promise.all([
    computeAcademicKPIs(), computeFinanceKPIs(), computeEsgKPIs(),
    computeHrKPIs(), computeResearchKPIs(), computePartnershipKPIs()
  ])

  const { data: faculties } = await supabase.from('dim_faculty').select('*')

  return { faculties, academic, finance, esg, hr, research, partnerships }
}
