import { Router } from 'express'
import {
  computeAcademicKPIs, computeFinanceKPIs, computeEsgKPIs,
  computeHrKPIs, computeResearchKPIs, computePartnershipKPIs,
  computeOverview
} from '../engine/kpiEngine.js'
import { supabase } from '../lib/supabase.js'

const router = Router()

router.get('/overview', async (req, res) => {
  try {
    const data = await computeOverview()
    res.json(data)
  } catch (err) { res.status(500).json({ error: err.message }) }
})

router.get('/academic/:facultyId?', async (req, res) => {
  try {
    const data = await computeAcademicKPIs(req.params.facultyId)
    res.json(data)
  } catch (err) { res.status(500).json({ error: err.message }) }
})

router.get('/finance/:facultyId?', async (req, res) => {
  try {
    const data = await computeFinanceKPIs(req.params.facultyId)
    res.json(data)
  } catch (err) { res.status(500).json({ error: err.message }) }
})

router.get('/esg/:facultyId?', async (req, res) => {
  try {
    const data = await computeEsgKPIs(req.params.facultyId)
    res.json(data)
  } catch (err) { res.status(500).json({ error: err.message }) }
})

router.get('/hr/:facultyId?', async (req, res) => {
  try {
    const data = await computeHrKPIs(req.params.facultyId)
    res.json(data)
  } catch (err) { res.status(500).json({ error: err.message }) }
})

router.get('/research/:facultyId?', async (req, res) => {
  try {
    const data = await computeResearchKPIs(req.params.facultyId)
    res.json(data)
  } catch (err) { res.status(500).json({ error: err.message }) }
})

router.get('/partnerships/:facultyId?', async (req, res) => {
  try {
    const data = await computePartnershipKPIs(req.params.facultyId)
    res.json(data)
  } catch (err) { res.status(500).json({ error: err.message }) }
})

// ── Detailed Agreements with expiry info ──
router.get('/agreements/:facultyId?', async (req, res) => {
  try {
    const query = supabase.from('fact_agreement')
      .select('*, dim_faculty(faculty_name), dim_partner_institution(institution_name, country, city, world_ranking, website)')
      .order('end_date', { ascending: true })
    if (req.params.facultyId) query.eq('faculty_id', req.params.facultyId)
    const { data, error } = await query
    if (error) throw error

    const now = new Date()
    const enriched = data.map(ag => {
      const endDate = new Date(ag.end_date)
      const startDate = new Date(ag.start_date)
      const daysLeft = Math.floor((endDate - now) / (1000 * 60 * 60 * 24))
      const durationMonths = Math.floor((endDate - startDate) / (1000 * 60 * 60 * 24 * 30))
      let urgency = 'safe'
      if (daysLeft < 0) urgency = 'expired'
      else if (daysLeft <= 90) urgency = 'critical'
      else if (daysLeft <= 180) urgency = 'attention'

      return {
        ...ag,
        faculty_short: ag.dim_faculty?.faculty_name?.split(' - ')[0],
        partner_name: ag.dim_partner_institution?.institution_name,
        partner_country: ag.dim_partner_institution?.country,
        partner_city: ag.dim_partner_institution?.city,
        partner_ranking: ag.dim_partner_institution?.world_ranking,
        partner_website: ag.dim_partner_institution?.website,
        days_left: daysLeft,
        duration_months: durationMonths,
        urgency,
      }
    })

    const summary = {
      total: enriched.length,
      active: enriched.filter(a => a.status === 'active').length,
      expired_count: enriched.filter(a => a.urgency === 'expired').length,
      expiring_soon: enriched.filter(a => a.urgency === 'critical').length,
      needs_attention: enriched.filter(a => a.urgency === 'attention').length,
      international: enriched.filter(a => a.is_international).length,
    }

    res.json({ summary, agreements: enriched })
  } catch (err) { res.status(500).json({ error: err.message }) }
})

// ── Detailed Research Projects with deadlines ──
router.get('/projects/:facultyId?', async (req, res) => {
  try {
    const query = supabase.from('fact_research_project')
      .select('*, dim_faculty(faculty_name)')
      .order('end_date', { ascending: true })
    if (req.params.facultyId) query.eq('faculty_id', req.params.facultyId)
    const { data, error } = await query
    if (error) throw error

    const now = new Date()
    const enriched = data.map(p => {
      const endDate = new Date(p.end_date)
      const daysLeft = Math.floor((endDate - now) / (1000 * 60 * 60 * 24))
      let urgency = 'on_track'
      if (daysLeft < 0) urgency = 'overdue'
      else if (daysLeft <= 90) urgency = 'ending_soon'

      return {
        ...p,
        faculty_short: p.dim_faculty?.faculty_name?.split(' - ')[0],
        days_left: daysLeft,
        urgency,
        funding_display: `${(p.funding_amount / 1000).toFixed(0)}K TND`,
      }
    })

    res.json({ projects: enriched })
  } catch (err) { res.status(500).json({ error: err.message }) }
})

export default router
