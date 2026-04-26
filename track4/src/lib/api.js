import { supabase } from './supabase'

// ── ACADEMIC ──────────────────────────────────────────────
export async function fetchAcademicSummary() {
  const { data, error } = await supabase
    .from('kpi_academic_summary')
    .select('faculty_id, academic_year, total_students, success_rate, attendance_rate, dropout_rate, repetition_rate, avg_grade, progression_rate, dim_faculty(faculty_name)')
    .order('academic_year', { ascending: true })
  if (error) throw error
  return data
}

export async function fetchEnrollmentTrend() {
  const { data, error } = await supabase
    .from('fact_enrollment')
    .select('academic_year, status, program_id, student_id, dim_program(program_name, faculty_id, dim_faculty(faculty_name))')
  if (error) throw error
  return data
}

export async function fetchGrades() {
  const { data, error } = await supabase
    .from('fact_grades')
    .select('overall_score, is_pass, is_repeat, academic_year, student_id, dim_student(faculty_id, dim_faculty(faculty_name))')
  if (error) throw error
  return data
}

// ── EMPLOYMENT ────────────────────────────────────────────
export async function fetchEmploymentSummary() {
  const { data, error } = await supabase
    .from('kpi_employment_summary')
    .select('*, dim_faculty(faculty_name)')
    .order('survey_year', { ascending: true })
  if (error) throw error
  return data
}

// ── FINANCE ───────────────────────────────────────────────
export async function fetchFinanceSummary() {
  const { data, error } = await supabase
    .from('kpi_finance_summary')
    .select('*, dim_faculty(faculty_name)')
    .order('fiscal_year', { ascending: true })
  if (error) throw error
  return data
}

export async function fetchBudgetByDept() {
  const { data, error } = await supabase
    .from('fact_budget')
    .select('faculty_id, department_id, fiscal_year, allocated_amount, consumed_amount, execution_rate, dim_faculty(faculty_name), dim_department(dept_name)')
  if (error) throw error
  return data
}

// ── ESG ───────────────────────────────────────────────────
export async function fetchEsgSummary() {
  const { data, error } = await supabase
    .from('kpi_esg_summary')
    .select('*, dim_faculty(faculty_name)')
    .order('year', { ascending: true })
  if (error) throw error
  return data
}

export async function fetchEnergyTrend() {
  const { data, error } = await supabase
    .from('fact_energy')
    .select('month, electricity_kwh, gas_kwh, solar_kwh, total_kwh, co2_kg, facility_id, dim_facility(faculty_id, dim_faculty(faculty_name))')
    .order('month', { ascending: true })
  if (error) throw error
  return data
}

export async function fetchMobility() {
  const { data, error } = await supabase
    .from('fact_mobility')
    .select('faculty_id, transport_mode, is_sustainable, respondent_count, survey_year, dim_faculty(faculty_name)')
  if (error) throw error
  return data
}

// ── HR ────────────────────────────────────────────────────
export async function fetchHrSummary() {
  const { data, error } = await supabase
    .from('kpi_hr_summary')
    .select('*, dim_faculty(faculty_name)')
    .order('academic_year', { ascending: true })
  if (error) throw error
  return data
}

export async function fetchTraining() {
  const { data, error } = await supabase
    .from('fact_training')
    .select('type, hours, is_certified, academic_year, staff_id, dim_staff(faculty_id, dim_faculty(faculty_name))')
  if (error) throw error
  return data
}

// ── RESEARCH ──────────────────────────────────────────────
export async function fetchResearchSummary() {
  const { data, error } = await supabase
    .from('kpi_research_summary')
    .select('*, dim_faculty(faculty_name)')
    .order('year', { ascending: true })
  if (error) throw error
  return data
}

export async function fetchPublications() {
  const { data, error } = await supabase
    .from('fact_publication')
    .select('pub_type, publication_year, is_international, citation_count, faculty_id, dim_faculty(faculty_name)')
  if (error) throw error
  return data
}

// ── INFRASTRUCTURE ────────────────────────────────────────
export async function fetchInfraSummary() {
  const { data, error } = await supabase
    .from('kpi_infra_summary')
    .select('*, dim_faculty(faculty_name)')
  if (error) throw error
  return data
}

export async function fetchEquipmentStatus() {
  const { data, error } = await supabase
    .from('fact_it_equipment')
    .select('condition, is_available, equipment_type, facility_id, dim_facility(faculty_id, dim_faculty(faculty_name))')
  if (error) throw error
  return data
}

// ── PARTNERSHIPS ──────────────────────────────────────────
export async function fetchPartnershipSummary() {
  const { data, error } = await supabase
    .from('kpi_partnership_summary')
    .select('*, dim_faculty(faculty_name)')
    .order('academic_year', { ascending: true })
  if (error) throw error
  return data
}

export async function fetchFaculties() {
  const { data, error } = await supabase
    .from('dim_faculty')
    .select('faculty_id, faculty_name, city, established_year, dean_name')
  if (error) throw error
  return data
}

// ── BACKEND API (Express :3001) ──────────────────────────
const API_BASE = 'http://localhost:3001/api'

export async function fetchAlerts(faculty) {
  const url = faculty ? `${API_BASE}/alerts?faculty=${faculty}` : `${API_BASE}/alerts`
  const res = await fetch(url)
  if (!res.ok) throw new Error('Failed to fetch alerts')
  return res.json()
}

export async function acknowledgeAlert(id) {
  const res = await fetch(`${API_BASE}/alerts/${id}/acknowledge`, { method: 'POST' })
  return res.json()
}

export async function fetchAIInsights(facultyId) {
  const res = await fetch(`${API_BASE}/ai/insights/${facultyId}`)
  if (!res.ok) throw new Error('Failed to fetch AI insights')
  return res.json()
}

export async function fetchAIComparison() {
  const res = await fetch(`${API_BASE}/ai/compare`)
  if (!res.ok) throw new Error('Failed to fetch AI comparison')
  return res.json()
}

export async function fetchAIFaculties() {
  const res = await fetch(`${API_BASE}/ai/faculties`)
  if (!res.ok) throw new Error('Failed to fetch faculties')
  return res.json()
}

export async function fetchAgreements(facultyId) {
  const url = facultyId ? `${API_BASE}/kpi/agreements/${facultyId}` : `${API_BASE}/kpi/agreements`
  const res = await fetch(url)
  if (!res.ok) throw new Error('Failed to fetch agreements')
  return res.json()
}

export async function fetchProjects(facultyId) {
  const url = facultyId ? `${API_BASE}/kpi/projects/${facultyId}` : `${API_BASE}/kpi/projects`
  const res = await fetch(url)
  if (!res.ok) throw new Error('Failed to fetch projects')
  return res.json()
}

