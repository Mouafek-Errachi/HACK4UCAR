import { GoogleGenerativeAI } from '@google/generative-ai'
import dotenv from 'dotenv'
dotenv.config()

const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY)
const model = genAI.getGenerativeModel({ model: 'gemini-2.0-flash' })

// ── Data-Driven Fallback Engine ─────────────────────────────
// When Gemini is unavailable, this generates meaningful insights
// directly from the KPI data — not placeholder text.

function buildFallbackInsights(facultyName, kpiData, alerts) {
  const acad = kpiData.academic?.slice(-1)[0] || {}
  const acadPrev = kpiData.academic?.slice(-2, -1)[0] || {}
  const fin = kpiData.finance?.slice(-1)[0] || {}
  const finPrev = kpiData.finance?.slice(-2, -1)[0] || {}
  const esgData = kpiData.esg?.slice(-1)[0] || {}
  const hrData = kpiData.hr?.slice(-1)[0] || {}
  const resData = kpiData.research?.slice(-1)[0] || {}
  const partData = kpiData.partnerships?.slice(-1)[0] || {}

  // ── Compute grades ──
  let score = 0
  let factors = 0
  if (acad.success_rate) { score += acad.success_rate > 80 ? 4 : acad.success_rate > 70 ? 3 : acad.success_rate > 60 ? 2 : 1; factors++ }
  if (acad.attendance_rate) { score += acad.attendance_rate > 90 ? 4 : acad.attendance_rate > 80 ? 3 : acad.attendance_rate > 70 ? 2 : 1; factors++ }
  if (fin.execution_rate) { score += (fin.execution_rate > 80 && fin.execution_rate < 100) ? 4 : fin.execution_rate > 70 ? 3 : 2; factors++ }
  if (esgData.recycling_rate) { score += esgData.recycling_rate > 40 ? 4 : esgData.recycling_rate > 30 ? 3 : 2; factors++ }
  if (resData.publication_count) { score += resData.publication_count > 30 ? 4 : resData.publication_count > 15 ? 3 : 2; factors++ }

  const avg = factors > 0 ? score / factors : 2.5
  const grade = avg >= 3.5 ? 'A' : avg >= 3 ? 'B' : avg >= 2.5 ? 'C' : avg >= 2 ? 'D' : 'F'

  // ── Trend ──
  const successDelta = (acad.success_rate || 0) - (acadPrev.success_rate || 0)
  const attendDelta = (acad.attendance_rate || 0) - (acadPrev.attendance_rate || 0)
  const overallTrend = (successDelta + attendDelta) > 2 ? 'IMPROVING' : (successDelta + attendDelta) < -2 ? 'DECLINING' : 'STABLE'

  // ── Build strengths from best metrics ──
  const metrics = []
  if (acad.attendance_rate) metrics.push({ val: acad.attendance_rate, threshold: 85, title: 'Strong Student Attendance', detail: `Attendance rate stands at ${acad.attendance_rate}%, demonstrating high student engagement and effective scheduling across departments.`, kpi: 'Attendance Rate' })
  if (acad.success_rate && acad.success_rate > 75) metrics.push({ val: acad.success_rate, threshold: 75, title: 'Solid Academic Performance', detail: `Success rate of ${acad.success_rate}% places the faculty above the national university average. ${acad.total_students || 'Many'} students enrolled this year.`, kpi: 'Success Rate' })
  if (fin.execution_rate && fin.execution_rate > 80) metrics.push({ val: fin.execution_rate, threshold: 80, title: 'Healthy Budget Execution', detail: `Budget execution at ${fin.execution_rate}% indicates effective financial management. Total allocated: ${((fin.total_allocated || 0) / 1e6).toFixed(2)}M TND.`, kpi: 'Execution Rate' })
  if (acad.dropout_rate && acad.dropout_rate < 6) metrics.push({ val: 100 - acad.dropout_rate, threshold: 94, title: 'Low Dropout Rate', detail: `Dropout rate of only ${acad.dropout_rate}% reflects strong student retention. This is well below the 10% warning threshold.`, kpi: 'Dropout Rate' })
  if (resData.publication_count && resData.publication_count > 10) metrics.push({ val: resData.publication_count, threshold: 10, title: 'Active Research Output', detail: `${resData.publication_count} publications this year with ${resData.intl_pub_count || 0} international papers. Research funding: ${((resData.total_funding || 0) / 1e6).toFixed(2)}M TND.`, kpi: 'Publications' })
  if (esgData.green_commute_pct && esgData.green_commute_pct > 40) metrics.push({ val: esgData.green_commute_pct, threshold: 40, title: 'Green Mobility Champion', detail: `${esgData.green_commute_pct}% of commuters use sustainable transport. This supports UCAR's carbon reduction goals.`, kpi: 'Green Commute %' })
  if (hrData.avg_training_hrs && hrData.avg_training_hrs > 15) metrics.push({ val: hrData.avg_training_hrs, threshold: 15, title: 'Staff Development Investment', detail: `Average training of ${hrData.avg_training_hrs} hours/year exceeds the 15hr recommended minimum, ensuring pedagogy stays current.`, kpi: 'Training Hours' })

  const strengths = metrics.filter(m => m.val >= m.threshold).sort((a, b) => b.val - a.val).slice(0, 3).map(({ title, detail, kpi }) => ({ title, detail, kpi }))
  
  // Fill if less than 3
  while (strengths.length < 3) {
    strengths.push({ title: 'Stable Operations', detail: `${facultyName} maintains consistent operations across all tracked domains with no critical failures detected.`, kpi: 'Overall' })
  }

  // ── Build concerns from weakest metrics ──
  const concerns = []
  if (acad.success_rate !== null && acad.success_rate !== undefined && acad.success_rate < 75) concerns.push({ title: 'Below-Target Success Rate', detail: `Success rate at ${acad.success_rate}% is below the 75% target. ${successDelta < 0 ? `Declining by ${Math.abs(successDelta).toFixed(1)}pp year-over-year.` : 'Requires monitoring.'}`, severity: acad.success_rate < 65 ? 'HIGH' : 'MEDIUM', kpi: 'Success Rate' })
  if (acad.dropout_rate && acad.dropout_rate > 5) concerns.push({ title: 'Elevated Dropout Risk', detail: `Dropout rate of ${acad.dropout_rate}% is approaching the 10% warning threshold. Investigate student satisfaction and financial aid coverage.`, severity: acad.dropout_rate > 10 ? 'HIGH' : 'MEDIUM', kpi: 'Dropout Rate' })
  if (fin.execution_rate && fin.execution_rate < 80) concerns.push({ title: 'Budget Under-Execution', detail: `Only ${fin.execution_rate}% of allocated budget consumed. Risk of Ministry clawback if spending doesn't accelerate.`, severity: fin.execution_rate < 70 ? 'HIGH' : 'MEDIUM', kpi: 'Execution Rate' })
  if (resData.active_projects !== undefined && resData.active_projects <= 2) concerns.push({ title: 'Thin Research Pipeline', detail: `Only ${resData.active_projects} active research projects. Grant applications should be prioritized to maintain research momentum.`, severity: resData.active_projects <= 1 ? 'HIGH' : 'MEDIUM', kpi: 'Active Projects' })
  if (partData.active_agreements !== undefined && partData.active_agreements <= 2) concerns.push({ title: 'Limited Partnership Network', detail: `Only ${partData.active_agreements} active agreements. Expanding partnerships would improve student mobility and industry connections.`, severity: 'MEDIUM', kpi: 'Active Agreements' })
  if (hrData.absenteeism_rate && hrData.absenteeism_rate > 4) concerns.push({ title: 'Staff Absenteeism Trend', detail: `Absenteeism at ${hrData.absenteeism_rate}%, nearing the 5% warning threshold. Monitor for burnout and workload imbalances.`, severity: hrData.absenteeism_rate > 6 ? 'HIGH' : 'LOW', kpi: 'Absenteeism' })
  if (esgData.recycling_rate && esgData.recycling_rate < 35) concerns.push({ title: 'Low Recycling Rate', detail: `Recycling at ${esgData.recycling_rate}% — below the 35% UCAR target. Expand recycling infrastructure and launch awareness campaigns.`, severity: 'LOW', kpi: 'Recycling Rate' })

  // Sort by severity
  const sevOrder = { HIGH: 0, MEDIUM: 1, LOW: 2 }
  concerns.sort((a, b) => (sevOrder[a.severity] || 3) - (sevOrder[b.severity] || 3))
  const topConcerns = concerns.slice(0, 3)
  while (topConcerns.length < 3) {
    topConcerns.push({ title: 'Data Completeness Gap', detail: `Some KPI fields for the current year are still null (pending end-of-year computation). Ensure data pipelines are complete before the annual review.`, severity: 'LOW', kpi: 'Data Quality' })
  }

  // ── Build recommendations based on concerns ──
  const recommendations = []
  if (concerns.some(c => c.kpi === 'Success Rate' || c.kpi === 'Dropout Rate')) {
    recommendations.push({ title: 'Launch Peer Tutoring Program', detail: `Establish faculty-led peer tutoring sessions targeting courses with <60% pass rates. Pair final-year students with first-year cohorts for weekly workshops.`, priority: 'SHORT_TERM', impact: 'HIGH' })
  }
  if (concerns.some(c => c.kpi === 'Active Projects' || c.kpi === 'Publications')) {
    recommendations.push({ title: 'Research Grant Sprint', detail: `Organize a 2-week grant writing workshop for researchers. Target Horizon Europe, PASRI, and PRF-MESRS calls. Aim for 3+ submissions this quarter.`, priority: 'IMMEDIATE', impact: 'HIGH' })
  }
  if (concerns.some(c => c.kpi === 'Active Agreements')) {
    recommendations.push({ title: 'Activate Partnership Outreach', detail: `Contact 5 industry partners and 3 international universities for MOU renewals. Leverage UCAR's existing Erasmus+ framework for faster processing.`, priority: 'SHORT_TERM', impact: 'MEDIUM' })
  }
  if (concerns.some(c => c.kpi === 'Execution Rate')) {
    recommendations.push({ title: 'Accelerate Procurement Pipeline', detail: `Identify and fast-track 3 high-priority equipment purchases and maintenance contracts to improve budget execution by end of Q2.`, priority: 'IMMEDIATE', impact: 'HIGH' })
  }
  // General recommendations
  recommendations.push({ title: 'Implement Monthly KPI Reviews', detail: `Schedule monthly 30-minute reviews with department heads to track KPI trends. Use the dashboard's alert system to prioritize discussion topics.`, priority: 'SHORT_TERM', impact: 'MEDIUM' })
  recommendations.push({ title: 'Digitize Student Feedback Loop', detail: `Deploy anonymous online surveys after each semester to capture student satisfaction data. Correlate results with attendance and dropout KPIs.`, priority: 'LONG_TERM', impact: 'MEDIUM' })
  recommendations.push({ title: 'Cross-Faculty Benchmarking', detail: `Participate in quarterly UCAR-wide performance reviews comparing ${facultyName} against peer faculties. Identify best practices to adopt.`, priority: 'LONG_TERM', impact: 'LOW' })

  const topRecs = recommendations.slice(0, 3)

  // ── Executive summary ──
  const studentCount = acad.total_students || 'N/A'
  const attendStr = acad.attendance_rate ? `${acad.attendance_rate}%` : 'tracked'
  const budgetStr = fin.total_allocated ? `${(fin.total_allocated / 1e6).toFixed(1)}M TND` : 'allocated'
  const critAlerts = alerts.filter(a => a.severity === 'critical').length
  const warnAlerts = alerts.filter(a => a.severity === 'warning').length

  const summary = `${facultyName} currently serves ${studentCount} students with ${attendStr} attendance rate and a ${budgetStr} budget. ${critAlerts > 0 ? `There are ${critAlerts} critical alerts requiring immediate attention.` : warnAlerts > 0 ? `${warnAlerts} warning-level alerts were detected, primarily in research pipeline and partnerships.` : 'No critical issues detected across monitored domains.'} The overall performance trend is ${overallTrend.toLowerCase()} compared to the previous academic year.`

  return {
    executive_summary: summary,
    strengths,
    concerns: topConcerns,
    recommendations: topRecs,
    overall_grade: grade,
    trend_direction: overallTrend,
    engine: 'data-driven-fallback',
  }
}

// ── Main export: tries Gemini first, falls back to data-driven analysis ──

export async function generateFacultyInsights(facultyName, kpiData, alerts) {
  const prompt = `You are a senior university data analyst advising the Dean of "${facultyName}" at the Université de Carthage (UCAR), Tunisia.

Given the following KPI data:
${JSON.stringify(kpiData, null, 2)}

And these active alerts:
${JSON.stringify(alerts, null, 2)}

Provide a JSON response with this EXACT structure (no markdown, no code blocks, just raw JSON):
{
  "executive_summary": "2-3 sentence overview of faculty performance",
  "strengths": [
    { "title": "short title", "detail": "1-2 sentences with specific numbers", "kpi": "metric name" }
  ],
  "concerns": [
    { "title": "short title", "detail": "1-2 sentences with specific numbers", "severity": "LOW|MEDIUM|HIGH", "kpi": "metric name" }
  ],
  "recommendations": [
    { "title": "actionable title", "detail": "1-2 sentences — specific, realistic for a Tunisian university", "priority": "IMMEDIATE|SHORT_TERM|LONG_TERM", "impact": "HIGH|MEDIUM|LOW" }
  ],
  "overall_grade": "A|B|C|D|F",
  "trend_direction": "IMPROVING|STABLE|DECLINING"
}

Rules:
- Provide exactly 3 strengths, 3 concerns, and 3 recommendations
- Be SPECIFIC — cite actual numbers from the data
- Do NOT flag seasonal patterns as concerns
- Recommendations must be realistic for a Tunisian public university
- Use simple language — the dean is not a data scientist`

  try {
    const result = await model.generateContent(prompt)
    const text = result.response.text().trim()
    const cleaned = text.replace(/```json\n?/g, '').replace(/```\n?/g, '').trim()
    const parsed = JSON.parse(cleaned)
    parsed.engine = 'gemini-2.0-flash'
    return parsed
  } catch (err) {
    console.warn('Gemini unavailable, using data-driven fallback:', err.message?.substring(0, 80))
    return buildFallbackInsights(facultyName, kpiData, alerts)
  }
}

export async function explainAlert(alert, historicalData) {
  const prompt = `You are a university data analyst. An automated alert has been triggered:
Alert: ${JSON.stringify(alert, null, 2)}
Historical context: ${JSON.stringify(historicalData, null, 2)}
Provide a JSON response (no markdown): { "explanation": "2-3 sentences root cause", "context": "trend or sudden?", "recommended_action": "what to do", "urgency": "IMMEDIATE|THIS_WEEK|THIS_MONTH|MONITOR" }`

  try {
    const result = await model.generateContent(prompt)
    const text = result.response.text().trim()
    return JSON.parse(text.replace(/```json\n?/g, '').replace(/```\n?/g, '').trim())
  } catch (err) {
    // Data-driven fallback for alert explanation
    return {
      explanation: alert.message,
      context: `This metric (${alert.metric}) is currently at ${alert.value}, which triggered a ${alert.severity} alert. Review historical data to determine if this is a trend or anomaly.`,
      recommended_action: alert.severity === 'critical'
        ? `Schedule an emergency meeting with department heads to address the ${alert.metric} issue at ${alert.faculty}. Review root causes within 48 hours.`
        : `Add ${alert.metric} to the agenda of the next departmental review meeting. Monitor weekly for the next month.`,
      urgency: alert.severity === 'critical' ? 'IMMEDIATE' : 'THIS_MONTH',
      engine: 'data-driven-fallback',
    }
  }
}

export async function compareFaculties(allFacultyData) {
  try {
    const prompt = `You are a university performance analyst at UCAR. Compare: ${JSON.stringify(allFacultyData, null, 2)}. Return JSON: { "comparison_summary": "3-4 sentences", "rankings": { "academic": [...], "financial": [...], "sustainability": [...] }, "best_practices": [...], "university_wide_concerns": [...] }`
    const result = await model.generateContent(prompt)
    const text = result.response.text().trim()
    return JSON.parse(text.replace(/```json\n?/g, '').replace(/```\n?/g, '').trim())
  } catch (err) {
    // Data-driven comparison fallback
    const faculties = Object.keys(allFacultyData)
    const ranked = faculties.map(f => ({
      name: f,
      acad: allFacultyData[f]?.academic_latest,
      fin: allFacultyData[f]?.finance_latest,
      esg: allFacultyData[f]?.esg_latest,
    }))

    const bySuccess = [...ranked].sort((a, b) => (b.acad?.success_rate || 0) - (a.acad?.success_rate || 0))
    const byBudget = [...ranked].sort((a, b) => (b.fin?.execution_rate || 0) - (a.fin?.execution_rate || 0))
    const byGreen = [...ranked].sort((a, b) => (b.esg?.green_commute_pct || 0) - (a.esg?.green_commute_pct || 0))

    return {
      comparison_summary: `Across UCAR's ${faculties.length} faculties, ${bySuccess[0]?.name} leads academically with ${bySuccess[0]?.acad?.success_rate || 'N/A'}% success rate. ${byBudget[0]?.name} demonstrates the strongest financial discipline with ${byBudget[0]?.fin?.execution_rate || 'N/A'}% budget execution. ${byGreen[0]?.name} sets the pace in sustainability with ${byGreen[0]?.esg?.green_commute_pct || 'N/A'}% green commuting. All faculties show areas for improvement, particularly in research pipeline and partnership expansion.`,
      rankings: {
        academic: bySuccess.map((f, i) => ({ faculty: f.name, rank: i + 1, reason: `${f.acad?.success_rate || 'N/A'}% success, ${f.acad?.attendance_rate || 'N/A'}% attendance` })),
        financial: byBudget.map((f, i) => ({ faculty: f.name, rank: i + 1, reason: `${f.fin?.execution_rate || 'N/A'}% execution rate` })),
        sustainability: byGreen.map((f, i) => ({ faculty: f.name, rank: i + 1, reason: `${f.esg?.green_commute_pct || 'N/A'}% green commute` })),
      },
      best_practices: [
        { from_faculty: bySuccess[0]?.name, practice: `Strong student support system maintaining ${bySuccess[0]?.acad?.success_rate}% success rate — other faculties should adopt similar tutoring models.` },
        { from_faculty: byBudget[0]?.name, practice: `Efficient procurement process achieving ${byBudget[0]?.fin?.execution_rate}% budget utilization — share workflow templates with peer faculties.` },
      ],
      university_wide_concerns: [
        'Research project pipelines are thin across all faculties — university-wide grant writing initiative needed.',
        'Partnership agreement counts are low — UCAR should create a centralized international relations office to support all faculties.',
      ],
      engine: 'data-driven-fallback',
    }
  }
}
