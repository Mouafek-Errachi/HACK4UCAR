import { Router } from 'express'
import { evaluateAllAlerts } from '../engine/alertEngine.js'

const router = Router()

// In-memory acknowledged alerts (would be DB-persisted in production)
const acknowledged = new Set()

router.get('/', async (req, res) => {
  try {
    const includeSuppressed = req.query.include_suppressed === 'true'
    const facultyFilter = req.query.faculty
    let alerts = await evaluateAllAlerts({ includeSuppressed })

    if (facultyFilter) {
      alerts = alerts.filter(a => a.faculty?.toLowerCase().includes(facultyFilter.toLowerCase()))
    }

    // Mark acknowledged status
    alerts = alerts.map(a => ({
      ...a,
      acknowledged: acknowledged.has(a.id),
    }))

    const summary = {
      total: alerts.length,
      critical: alerts.filter(a => a.severity === 'critical').length,
      warning: alerts.filter(a => a.severity === 'warning').length,
      suppressed: includeSuppressed ? alerts.filter(a => a.severity === 'suppressed').length : 0,
    }

    res.json({ summary, alerts })
  } catch (err) { res.status(500).json({ error: err.message }) }
})

router.post('/:id/acknowledge', (req, res) => {
  acknowledged.add(req.params.id)
  res.json({ success: true, id: req.params.id })
})

export default router
