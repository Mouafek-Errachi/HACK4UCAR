import { useState, useEffect } from 'react'
import { fetchAIInsights, fetchAIFaculties } from '../lib/api'

const GRADE_COLORS = { A: '#34d399', B: '#4f9cf9', C: '#fbbf24', D: '#f97316', F: '#ef4444', 'N/A': '#6b7280' }
const SEVERITY_COLORS = { HIGH: '#ef4444', MEDIUM: '#f97316', LOW: '#fbbf24' }
const PRIORITY_BADGES = { IMMEDIATE: '🔴', SHORT_TERM: '🟡', LONG_TERM: '🔵' }

export default function AIInsightsPage({ selectedFaculty }) {
  const [faculties, setFaculties] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [insights, setInsights] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetchAIFaculties()
      .then(data => {
        const list = data.value || data
        setFaculties(list)
        // Auto-select based on filter or first faculty
        if (selectedFaculty && list.length) {
          const match = list.find(f => f.name === selectedFaculty)
          if (match) setSelectedId(match.id)
        } else if (list.length && !selectedId) {
          setSelectedId(list[0].id)
        }
      })
      .catch(() => setFaculties([]))
  }, [selectedFaculty])

  useEffect(() => {
    if (!selectedId) return
    setLoading(true)
    setError(null)
    fetchAIInsights(selectedId)
      .then(d => setInsights(d))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [selectedId])

  const gradeColor = GRADE_COLORS[insights?.overall_grade] || '#6b7280'

  return (
    <div>
      <div className="section-title">🤖 AI-Powered Faculty Analysis</div>

      {/* Faculty selector */}
      <div style={{ display: 'flex', gap: 10, marginBottom: 20 }}>
        {faculties.map(f => (
          <button key={f.id} onClick={() => setSelectedId(f.id)} style={{
            padding: '8px 20px', borderRadius: 10,
            border: `2px solid ${selectedId === f.id ? 'var(--accent-blue)' : 'var(--border)'}`,
            background: selectedId === f.id ? 'rgba(79,156,249,0.12)' : 'var(--bg-card)',
            color: selectedId === f.id ? 'var(--accent-blue)' : 'var(--text-secondary)',
            fontSize: 13, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter',
            transition: 'all 0.2s',
          }}>{f.name}</button>
        ))}
      </div>

      {loading && (
        <div className="loading-screen" style={{ minHeight: 300 }}>
          <div className="spinner" />
          <p style={{ marginTop: 12, fontSize: 13, color: 'var(--text-muted)' }}>
            🧠 Gemini is analyzing {faculties.find(f => f.id === selectedId)?.name} data…
          </p>
        </div>
      )}

      {error && (
        <div className="chart-card" style={{ borderLeft: '3px solid var(--accent-amber)', padding: 20 }}>
          <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 6 }}>⚠️ AI Analysis Temporarily Unavailable</div>
          <p style={{ fontSize: 12, color: 'var(--text-muted)', margin: 0 }}>
            The Gemini API rate limit was reached. The analysis will auto-retry. Meanwhile, all KPI data and alerts remain fully functional.
          </p>
        </div>
      )}

      {!loading && insights && !insights.error && (
        <>
          {/* Executive Summary + Grade */}
          <div className="chart-card" style={{ marginBottom: 16, borderTop: `3px solid ${gradeColor}` }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: 16 }}>
              <div style={{
                width: 56, height: 56, borderRadius: 12,
                background: `${gradeColor}20`, color: gradeColor,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: 24, fontWeight: 900, flexShrink: 0,
              }}>{insights.overall_grade}</div>
              <div>
                <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 4 }}>Executive Summary</div>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6, margin: 0 }}>
                  {insights.executive_summary}
                </p>
                <div style={{ marginTop: 8, display: 'flex', gap: 12 }}>
                  <span style={{ fontSize: 11, padding: '2px 10px', borderRadius: 12, background: 'rgba(79,156,249,0.12)', color: 'var(--accent-blue)' }}>
                    Trend: {insights.trend_direction}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Strengths & Concerns */}
          <div className="chart-grid chart-grid-2">
            <div className="chart-card">
              <div className="chart-header"><div><div className="chart-title">💪 Strengths</div></div></div>
              {insights.strengths?.map((s, i) => (
                <div key={i} style={{
                  padding: '10px 12px', borderRadius: 8, marginBottom: 8,
                  background: 'rgba(52,211,153,0.06)', borderLeft: '3px solid var(--accent-green)',
                }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--accent-green)', marginBottom: 2 }}>{s.title}</div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)', lineHeight: 1.5 }}>{s.detail}</div>
                  {s.kpi && <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 3 }}>KPI: {s.kpi}</div>}
                </div>
              ))}
            </div>

            <div className="chart-card">
              <div className="chart-header"><div><div className="chart-title">⚠️ Areas of Concern</div></div></div>
              {insights.concerns?.map((c, i) => (
                <div key={i} style={{
                  padding: '10px 12px', borderRadius: 8, marginBottom: 8,
                  background: `${SEVERITY_COLORS[c.severity]}08`,
                  borderLeft: `3px solid ${SEVERITY_COLORS[c.severity] || '#f97316'}`,
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 2 }}>
                    <span style={{ fontSize: 12, fontWeight: 600, color: SEVERITY_COLORS[c.severity] || '#f97316' }}>{c.title}</span>
                    <span style={{ fontSize: 9, padding: '1px 6px', borderRadius: 8, background: `${SEVERITY_COLORS[c.severity]}20`, color: SEVERITY_COLORS[c.severity] }}>{c.severity}</span>
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--text-secondary)', lineHeight: 1.5 }}>{c.detail}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Recommendations */}
          <div className="chart-card" style={{ marginTop: 16 }}>
            <div className="chart-header"><div><div className="chart-title">📋 AI Recommendations</div><div className="chart-subtitle">Actionable steps for the Dean</div></div></div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 12 }}>
              {insights.recommendations?.map((r, i) => (
                <div key={i} style={{
                  padding: '14px 16px', borderRadius: 10,
                  background: 'rgba(79,156,249,0.04)', border: '1px solid var(--border)',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                    <span>{PRIORITY_BADGES[r.priority] || '⚪'}</span>
                    <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--text-primary)' }}>{r.title}</span>
                  </div>
                  <p style={{ fontSize: 11, color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
                    {r.detail}
                  </p>
                  <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
                    <span style={{ fontSize: 9, padding: '1px 8px', borderRadius: 8, background: 'rgba(79,156,249,0.1)', color: 'var(--accent-blue)' }}>{r.priority?.replace('_', ' ')}</span>
                    <span style={{ fontSize: 9, padding: '1px 8px', borderRadius: 8, background: 'rgba(52,211,153,0.1)', color: 'var(--accent-green)' }}>Impact: {r.impact}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}

      {!loading && insights?.error && (
        <div className="chart-card" style={{ borderLeft: '3px solid var(--accent-amber)', padding: 20 }}>
          <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 6 }}>⚠️ AI Rate Limit Reached</div>
          <p style={{ fontSize: 12, color: 'var(--text-muted)', margin: 0 }}>
            The Gemini API free-tier limit was reached. Please wait ~60 seconds and try again. Your KPI data and alerts are still available.
          </p>
          <button onClick={() => { setLoading(true); fetchAIInsights(selectedId).then(d => setInsights(d)).finally(() => setLoading(false)) }}
            style={{ marginTop: 12, padding: '6px 16px', borderRadius: 8, border: '1px solid var(--accent-blue)', background: 'transparent', color: 'var(--accent-blue)', cursor: 'pointer', fontSize: 12, fontFamily: 'Inter' }}>
            🔄 Retry Analysis
          </button>
        </div>
      )}
    </div>
  )
}
