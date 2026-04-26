import { THRESHOLDS } from './thresholds.js'
import { shouldSuppressAlert } from './contextRules.js'
import { supabase } from '../lib/supabase.js'

function shortName(fullName) {
  return fullName?.split(' - ')[0] || fullName || 'Unknown'
}

/**
 * Evaluate a single metric against its threshold definition.
 */
function evaluateMetric(domain, metricKey, value, facultyName, thresholdDef) {
  if (value === null || value === undefined) return null

  const { direction, warn, critical, warn_low, warn_high, critical_low, critical_high } = thresholdDef
  let severity = null
  let dirHint = null

  if (direction === 'below') {
    if (value < critical) severity = 'critical'
    else if (value < warn) severity = 'warning'
  } else if (direction === 'above') {
    if (value > critical) severity = 'critical'
    else if (value > warn) severity = 'warning'
  } else if (direction === 'below_or_equal') {
    if (value <= critical) severity = 'critical'
    else if (value <= warn) severity = 'warning'
  } else if (direction === 'range') {
    if (value < critical_low) { severity = 'critical'; dirHint = 'low' }
    else if (value < warn_low) { severity = 'warning'; dirHint = 'low' }
    else if (value > critical_high) { severity = 'critical'; dirHint = 'high' }
    else if (value > warn_high) { severity = 'warning'; dirHint = 'high' }
  }

  if (!severity) return null

  // Check context suppression
  const suppression = shouldSuppressAlert(domain, metricKey, value)
  if (suppression.suppressed) {
    return {
      domain, metric: metricKey, value, severity: 'suppressed',
      faculty: facultyName,
      message: `[Suppressed] ${suppression.reason}`,
      ruleId: suppression.ruleId,
    }
  }

  const msgFn = severity === 'critical' ? thresholdDef.critMsg : thresholdDef.warnMsg
  const message = msgFn(value, facultyName, dirHint)

  return {
    id: `${domain}_${metricKey}_${facultyName}_${Date.now()}`,
    domain,
    metric: thresholdDef.metric,
    metricKey,
    value,
    severity,
    faculty: facultyName,
    message,
    timestamp: new Date().toISOString(),
  }
}

/**
 * Run all threshold checks across all domains and faculties.
 * Returns an array of fired alerts (excluding suppressed ones by default).
 */
export async function evaluateAllAlerts({ includeSuppressed = false } = {}) {
  const alerts = []

  // ── Academic ──
  const { data: academic } = await supabase
    .from('kpi_academic_summary').select('*, dim_faculty(faculty_name)')
    .order('academic_year', { ascending: false })
  
  // Group by faculty, take latest year only
  const latestAcademic = {}
  academic?.forEach(r => {
    const f = shortName(r.dim_faculty?.faculty_name)
    if (!latestAcademic[f]) latestAcademic[f] = r
  })

  Object.entries(latestAcademic).forEach(([faculty, r]) => {
    for (const [metric, def] of Object.entries(THRESHOLDS.academic)) {
      const alert = evaluateMetric('academic', metric, r[metric], faculty, def)
      if (alert && (includeSuppressed || alert.severity !== 'suppressed')) {
        alerts.push(alert)
      }
    }
  })

  // ── Finance ──
  const { data: finance } = await supabase
    .from('kpi_finance_summary').select('*, dim_faculty(faculty_name)')
    .order('fiscal_year', { ascending: false })

  const latestFinance = {}
  finance?.forEach(r => {
    const f = shortName(r.dim_faculty?.faculty_name)
    if (!latestFinance[f]) latestFinance[f] = r
  })

  Object.entries(latestFinance).forEach(([faculty, r]) => {
    for (const [metric, def] of Object.entries(THRESHOLDS.finance)) {
      const alert = evaluateMetric('finance', metric, r[metric], faculty, def)
      if (alert && (includeSuppressed || alert.severity !== 'suppressed')) {
        alerts.push(alert)
      }
    }
  })

  // ── ESG ──
  const { data: esg } = await supabase
    .from('kpi_esg_summary').select('*, dim_faculty(faculty_name)')
    .order('year', { ascending: false })

  const latestEsg = {}
  esg?.forEach(r => {
    const f = shortName(r.dim_faculty?.faculty_name)
    if (!latestEsg[f]) latestEsg[f] = r
  })

  Object.entries(latestEsg).forEach(([faculty, r]) => {
    for (const [metric, def] of Object.entries(THRESHOLDS.esg)) {
      const alert = evaluateMetric('esg', metric, r[metric], faculty, def)
      if (alert && (includeSuppressed || alert.severity !== 'suppressed')) {
        alerts.push(alert)
      }
    }
  })

  // ── HR ──
  const { data: hr } = await supabase
    .from('kpi_hr_summary').select('*, dim_faculty(faculty_name)')
    .order('academic_year', { ascending: false })

  const latestHr = {}
  hr?.forEach(r => {
    const f = shortName(r.dim_faculty?.faculty_name)
    if (!latestHr[f]) latestHr[f] = r
  })

  Object.entries(latestHr).forEach(([faculty, r]) => {
    for (const [metric, def] of Object.entries(THRESHOLDS.hr)) {
      const alert = evaluateMetric('hr', metric, r[metric], faculty, def)
      if (alert && (includeSuppressed || alert.severity !== 'suppressed')) {
        alerts.push(alert)
      }
    }
  })

  // ── Research ──
  const { data: research } = await supabase
    .from('kpi_research_summary').select('*, dim_faculty(faculty_name)')
    .order('year', { ascending: false })

  const latestResearch = {}
  research?.forEach(r => {
    const f = shortName(r.dim_faculty?.faculty_name)
    if (!latestResearch[f]) latestResearch[f] = r
  })

  Object.entries(latestResearch).forEach(([faculty, r]) => {
    for (const [metric, def] of Object.entries(THRESHOLDS.research)) {
      const alert = evaluateMetric('research', metric, r[metric], faculty, def)
      if (alert && (includeSuppressed || alert.severity !== 'suppressed')) {
        alerts.push(alert)
      }
    }
  })

  // ── Partnerships ──
  const { data: partnerships } = await supabase
    .from('kpi_partnership_summary').select('*, dim_faculty(faculty_name)')
    .order('academic_year', { ascending: false })

  const latestPartner = {}
  partnerships?.forEach(r => {
    const f = shortName(r.dim_faculty?.faculty_name)
    if (!latestPartner[f]) latestPartner[f] = r
  })

  Object.entries(latestPartner).forEach(([faculty, r]) => {
    for (const [metric, def] of Object.entries(THRESHOLDS.partnerships)) {
      const alert = evaluateMetric('partnerships', metric, r[metric], faculty, def)
      if (alert && (includeSuppressed || alert.severity !== 'suppressed')) {
        alerts.push(alert)
      }
    }
  })

  // ── Agreement Expiry Alerts ──
  const { data: agreements } = await supabase
    .from('fact_agreement')
    .select('*, dim_faculty(faculty_name), dim_partner_institution(institution_name, country)')
    .eq('status', 'active')

  const now = new Date()
  agreements?.forEach(ag => {
    const endDate = new Date(ag.end_date)
    const facultyName = shortName(ag.dim_faculty?.faculty_name)
    const partnerName = ag.dim_partner_institution?.institution_name || 'Unknown partner'
    const partnerCountry = ag.dim_partner_institution?.country || ''
    const daysLeft = Math.floor((endDate - now) / (1000 * 60 * 60 * 24))
    const dateStr = endDate.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
    const typeLabel = ag.agreement_type?.replace('_', ' ').toUpperCase()

    if (daysLeft < 0) {
      alerts.push({
        id: `agreement_expired_${ag.agreement_id}_${Date.now()}`,
        domain: 'partnerships', metric: 'Agreement Expired', metricKey: 'agreement_expiry',
        value: `${Math.abs(daysLeft)} days overdue`, severity: 'critical',
        faculty: facultyName, timestamp: now.toISOString(),
        message: `${facultyName}: ${typeLabel} agreement with ${partnerName} (${partnerCountry}) expired on ${dateStr} — ${Math.abs(daysLeft)} days ago. Immediate renewal or formal closure required. Domains: ${ag.domains_covered}. Signed by: ${ag.signed_by}.`,
        details: { partner: partnerName, country: partnerCountry, type: ag.agreement_type, endDate: ag.end_date, domains: ag.domains_covered, signedBy: ag.signed_by },
      })
    } else if (daysLeft <= 90) {
      alerts.push({
        id: `agreement_expiring_90_${ag.agreement_id}_${Date.now()}`,
        domain: 'partnerships', metric: 'Agreement Expiring Soon', metricKey: 'agreement_expiry',
        value: `${daysLeft} days left`, severity: 'critical',
        faculty: facultyName, timestamp: now.toISOString(),
        message: `${facultyName}: ${typeLabel} agreement with ${partnerName} (${partnerCountry}) expires on ${dateStr} — only ${daysLeft} days left. Start renewal process immediately to avoid disruption to student mobility and collaborative research. Domains: ${ag.domains_covered}.`,
        details: { partner: partnerName, country: partnerCountry, type: ag.agreement_type, endDate: ag.end_date, daysLeft, domains: ag.domains_covered },
      })
    } else if (daysLeft <= 180) {
      alerts.push({
        id: `agreement_expiring_180_${ag.agreement_id}_${Date.now()}`,
        domain: 'partnerships', metric: 'Agreement Renewal Due', metricKey: 'agreement_expiry',
        value: `${daysLeft} days left`, severity: 'warning',
        faculty: facultyName, timestamp: now.toISOString(),
        message: `${facultyName}: ${typeLabel} agreement with ${partnerName} (${partnerCountry}) expires on ${dateStr} (${daysLeft} days). Plan renewal discussions. Domains: ${ag.domains_covered}.`,
        details: { partner: partnerName, country: partnerCountry, type: ag.agreement_type, endDate: ag.end_date, daysLeft, domains: ag.domains_covered },
      })
    }
  })

  // ── Research Project Deadline Alerts ──
  const { data: projects } = await supabase
    .from('fact_research_project')
    .select('*, dim_faculty(faculty_name)')
    .eq('status', 'active')

  projects?.forEach(proj => {
    const endDate = new Date(proj.end_date)
    const facultyName = shortName(proj.dim_faculty?.faculty_name)
    const daysLeft = Math.floor((endDate - now) / (1000 * 60 * 60 * 24))
    const dateStr = endDate.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
    const fundingStr = (proj.funding_amount / 1000).toFixed(0) + 'K TND'

    if (daysLeft < 0) {
      alerts.push({
        id: `project_overdue_${proj.project_id}_${Date.now()}`,
        domain: 'research', metric: 'Project Overdue', metricKey: 'project_deadline',
        value: `${Math.abs(daysLeft)} days overdue`, severity: 'critical',
        faculty: facultyName, timestamp: now.toISOString(),
        message: `${facultyName}: Research project "${proj.title}" was due on ${dateStr} — ${Math.abs(daysLeft)} days overdue. Funding: ${fundingStr} from ${proj.funding_source}. Submit final deliverables or request extension immediately.`,
        details: { title: proj.title, endDate: proj.end_date, funding: proj.funding_amount, source: proj.funding_source },
      })
    } else if (daysLeft <= 90) {
      alerts.push({
        id: `project_ending_${proj.project_id}_${Date.now()}`,
        domain: 'research', metric: 'Project Deadline Approaching', metricKey: 'project_deadline',
        value: `${daysLeft} days left`, severity: 'warning',
        faculty: facultyName, timestamp: now.toISOString(),
        message: `${facultyName}: Research project "${proj.title}" ends on ${dateStr} (${daysLeft} days). Ensure deliverables are on track. Funding: ${fundingStr} from ${proj.funding_source}.`,
        details: { title: proj.title, endDate: proj.end_date, daysLeft, funding: proj.funding_amount, source: proj.funding_source },
      })
    }
  })

  // Sort: critical first, then warning
  alerts.sort((a, b) => {
    const order = { critical: 0, warning: 1, suppressed: 2 }
    return (order[a.severity] || 3) - (order[b.severity] || 3)
  })

  return alerts
}
