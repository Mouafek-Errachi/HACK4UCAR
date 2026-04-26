import { useState, useEffect } from 'react'
import { fetchAlerts, acknowledgeAlert } from '../lib/api'

const SEVERITY_ICONS = { critical: '🔴', warning: '🟡', info: '🟢' }
const DOMAIN_ICONS = { academic: '📚', finance: '💰', esg: '🌱', hr: '👥', research: '🔬', partnerships: '🤝' }

export default function AlertsPanel({ isOpen, onClose, selectedFaculty }) {
  const [alertData, setAlertData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    if (!isOpen) return
    setLoading(true)
    fetchAlerts(selectedFaculty || '')
      .then(d => setAlertData(d))
      .catch(() => setAlertData({ summary: { total: 0 }, alerts: [] }))
      .finally(() => setLoading(false))
  }, [isOpen, selectedFaculty])

  if (!isOpen) return null

  const alerts = alertData?.alerts || []
  const filtered = filter === 'all' ? alerts : alerts.filter(a => a.severity === filter || a.domain === filter)

  const handleAck = async (id) => {
    await acknowledgeAlert(id)
    setAlertData(prev => ({
      ...prev,
      alerts: prev.alerts.map(a => a.id === id ? { ...a, acknowledged: true } : a)
    }))
  }

  return (
    <div style={{
      position: 'fixed', top: 0, right: 0, bottom: 0, width: 420,
      background: 'var(--bg-secondary)', borderLeft: '1px solid var(--border)',
      zIndex: 200, display: 'flex', flexDirection: 'column',
      boxShadow: '-8px 0 40px rgba(0,0,0,0.5)',
      animation: 'slideIn 0.25s ease',
    }}>
      <style>{`@keyframes slideIn { from { transform: translateX(100%); } to { transform: translateX(0); } }`}</style>

      {/* Header */}
      <div style={{
        padding: '16px 20px', borderBottom: '1px solid var(--border)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between'
      }}>
        <div>
          <div style={{ fontSize: 15, fontWeight: 700 }}>🔔 Alert Center</div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>
            {alertData?.summary?.critical || 0} critical · {alertData?.summary?.warning || 0} warnings
          </div>
        </div>
        <button onClick={onClose} style={{
          background: 'rgba(255,255,255,0.06)', border: 'none', color: 'var(--text-secondary)',
          width: 32, height: 32, borderRadius: 8, cursor: 'pointer', fontSize: 16,
        }}>✕</button>
      </div>

      {/* Filters */}
      <div style={{ padding: '10px 20px', display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {['all', 'critical', 'warning', 'academic', 'finance', 'research', 'partnerships'].map(f => (
          <button key={f} onClick={() => setFilter(f)} style={{
            padding: '3px 10px', borderRadius: 12, border: '1px solid var(--border)',
            background: filter === f ? 'var(--accent-blue)' : 'transparent',
            color: filter === f ? '#fff' : 'var(--text-muted)',
            fontSize: 11, cursor: 'pointer', fontFamily: 'Inter',
          }}>{f === 'all' ? 'All' : f.charAt(0).toUpperCase() + f.slice(1)}</button>
        ))}
      </div>

      {/* Alert List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '0 20px 20px' }}>
        {loading && <div className="loading-screen" style={{ minHeight: 120 }}><div className="spinner" /></div>}

        {!loading && filtered.length === 0 && (
          <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>
            <div style={{ fontSize: 32, marginBottom: 8 }}>✅</div>
            <div style={{ fontSize: 13 }}>No alerts — everything looks healthy!</div>
          </div>
        )}

        {!loading && filtered.map((alert, i) => (
          <div key={alert.id || i} style={{
            background: 'var(--bg-card)', border: '1px solid var(--border)',
            borderRadius: 10, padding: '14px 16px', marginBottom: 10,
            borderLeft: `3px solid ${alert.severity === 'critical' ? 'var(--accent-red)' : 'var(--accent-amber)'}`,
            opacity: alert.acknowledged ? 0.5 : 1,
            transition: 'opacity 0.3s',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
              <span>{SEVERITY_ICONS[alert.severity] || '⚪'}</span>
              <span>{DOMAIN_ICONS[alert.domain] || '📋'}</span>
              <span style={{ fontSize: 12, fontWeight: 600, color: alert.severity === 'critical' ? 'var(--accent-red)' : 'var(--accent-amber)' }}>
                {alert.metric}
              </span>
              <span style={{ marginLeft: 'auto', fontSize: 10, color: 'var(--text-muted)' }}>{alert.faculty}</span>
            </div>

            <p style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
              {alert.message}
            </p>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 10 }}>
              <span style={{ fontSize: 10, color: 'var(--text-muted)' }}>
                Value: <b style={{ color: 'var(--text-primary)' }}>{alert.value}</b>
              </span>
              {!alert.acknowledged && (
                <button onClick={() => handleAck(alert.id)} style={{
                  padding: '3px 10px', borderRadius: 6, border: '1px solid var(--border)',
                  background: 'transparent', color: 'var(--text-muted)',
                  fontSize: 10, cursor: 'pointer', fontFamily: 'Inter',
                }}>Acknowledge</button>
              )}
              {alert.acknowledged && (
                <span style={{ fontSize: 10, color: 'var(--accent-green)' }}>✓ Acknowledged</span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
