import { Router } from 'express'
import { generateFacultyInsights, explainAlert, compareFaculties } from '../engine/aiAnalyzer.js'
import { computeAcademicKPIs, computeFinanceKPIs, computeEsgKPIs, computeHrKPIs, computeResearchKPIs, computePartnershipKPIs } from '../engine/kpiEngine.js'
import { evaluateAllAlerts } from '../engine/alertEngine.js'
import { supabase } from '../lib/supabase.js'

const router = Router()

function shortName(n) { return n?.split(' - ')[0] || n || 'Unknown' }

// Cache to avoid spamming Gemini on every request (5 min TTL)
const insightCache = new Map()
const CACHE_TTL = 5 * 60 * 1000

router.get('/insights/:facultyId', async (req, res) => {
  try {
    const { facultyId } = req.params
    const cacheKey = `insights_${facultyId}`

    if (insightCache.has(cacheKey)) {
      const cached = insightCache.get(cacheKey)
      if (Date.now() - cached.timestamp < CACHE_TTL) {
        return res.json({ ...cached.data, cached: true })
      }
    }

    // Get faculty name
    const { data: faculty } = await supabase.from('dim_faculty').select('faculty_name').eq('faculty_id', facultyId).single()
    const facultyName = shortName(faculty?.faculty_name)

    // Gather all KPI data for this faculty
    const [academic, finance, esg, hr, research, partnerships] = await Promise.all([
      computeAcademicKPIs(facultyId), computeFinanceKPIs(facultyId),
      computeEsgKPIs(facultyId), computeHrKPIs(facultyId),
      computeResearchKPIs(facultyId), computePartnershipKPIs(facultyId),
    ])

    // Get alerts for this faculty
    const allAlerts = await evaluateAllAlerts()
    const facultyAlerts = allAlerts.filter(a => a.faculty === facultyName)

    const kpiData = {
      academic: academic.data?.slice(-3),
      finance: finance.data?.slice(-3),
      esg: esg.data?.slice(-3),
      hr: hr.data?.slice(-3),
      research: research.data?.slice(-3),
      partnerships: partnerships.data?.slice(-3),
      trends: academic.trends,
    }

    const insights = await generateFacultyInsights(facultyName, kpiData, facultyAlerts)

    // Cache result
    insightCache.set(cacheKey, { data: insights, timestamp: Date.now() })

    res.json(insights)
  } catch (err) {
    console.error('AI insights error:', err)
    res.status(500).json({ error: err.message })
  }
})

router.get('/explain-alert', async (req, res) => {
  try {
    const { domain, metric, faculty } = req.query
    if (!domain || !metric || !faculty) {
      return res.status(400).json({ error: 'Required: domain, metric, faculty query params' })
    }

    const allAlerts = await evaluateAllAlerts()
    const alert = allAlerts.find(a => a.domain === domain && a.metricKey === metric && a.faculty === faculty)

    if (!alert) return res.status(404).json({ error: 'Alert not found' })

    const explanation = await explainAlert(alert, {})
    res.json({ alert, explanation })
  } catch (err) {
    console.error('AI explain error:', err)
    res.status(500).json({ error: err.message })
  }
})

router.get('/compare', async (req, res) => {
  try {
    const cacheKey = 'compare_all'
    if (insightCache.has(cacheKey)) {
      const cached = insightCache.get(cacheKey)
      if (Date.now() - cached.timestamp < CACHE_TTL) {
        return res.json({ ...cached.data, cached: true })
      }
    }

    const { data: faculties } = await supabase.from('dim_faculty').select('faculty_id, faculty_name')
    const allData = {}

    for (const f of faculties) {
      const name = shortName(f.faculty_name)
      const [academic, finance, esg] = await Promise.all([
        computeAcademicKPIs(f.faculty_id),
        computeFinanceKPIs(f.faculty_id),
        computeEsgKPIs(f.faculty_id),
      ])
      allData[name] = {
        academic_latest: academic.data?.slice(-1)[0],
        finance_latest: finance.data?.slice(-1)[0],
        esg_latest: esg.data?.slice(-1)[0],
      }
    }

    const comparison = await compareFaculties(allData)
    insightCache.set(cacheKey, { data: comparison, timestamp: Date.now() })

    res.json(comparison)
  } catch (err) {
    console.error('AI compare error:', err)
    res.status(500).json({ error: err.message })
  }
})

// List available faculties for the AI endpoints
router.get('/faculties', async (req, res) => {
  try {
    const { data } = await supabase.from('dim_faculty').select('faculty_id, faculty_name')
    res.json(data.map(f => ({ id: f.faculty_id, name: shortName(f.faculty_name), full_name: f.faculty_name })))
  } catch (err) { res.status(500).json({ error: err.message }) }
})

export default router
