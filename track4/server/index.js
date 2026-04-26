import express from 'express'
import cors from 'cors'
import dotenv from 'dotenv'
dotenv.config()

import kpiRoutes from './routes/kpi.js'
import alertRoutes from './routes/alerts.js'
import aiRoutes from './routes/ai.js'
import chatRoutes from './routes/chat.js'

const app = express()
const PORT = process.env.PORT || 3001

app.use(cors())
app.use(express.json())

// ── Health check ──
app.get('/api/health', (req, res) => {
  res.json({
    status: 'ok',
    service: 'UCAR Nexus Backend',
    timestamp: new Date().toISOString(),
    version: '1.0.0',
  })
})

// ── Routes ──
app.use('/api/kpi', kpiRoutes)
app.use('/api/alerts', alertRoutes)
app.use('/api/ai', aiRoutes)
app.use('/api/chat', chatRoutes)

// ── Start ──
app.listen(PORT, () => {
  console.log(`\n  🚀 UCAR Nexus Backend`)
  console.log(`  ── API:     http://localhost:${PORT}/api`)
  console.log(`  ── Health:  http://localhost:${PORT}/api/health`)
  console.log(`  ── KPIs:    http://localhost:${PORT}/api/kpi/overview`)
  console.log(`  ── Alerts:  http://localhost:${PORT}/api/alerts`)
  console.log(`  ── AI:      http://localhost:${PORT}/api/ai/faculties`)
  console.log(`  ── Chat:    http://localhost:${PORT}/api/chat\n`)
})
