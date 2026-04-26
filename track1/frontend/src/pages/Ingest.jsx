import { useEffect, useState } from 'react'
import axios from 'axios'
import { Upload, FileText, CheckCircle2, XCircle, Loader2, AlertCircle, Database, Zap, Sparkles, Box } from 'lucide-react'
import * as XLSX from 'xlsx'

const IMAGE_EXTS = new Set(['png', 'jpg', 'jpeg', 'gif', 'webp'])

function getExt(name = '') {
  const parts = name.toLowerCase().split('.')
  return parts.length > 1 ? parts.pop() : ''
}

function detectDelimiter(line = '') {
  const candidates = [',', ';', '\t', '|']
  let best = ','
  let bestScore = 0
  candidates.forEach((d) => {
    const score = line.split(d).length
    if (score > bestScore) {
      best = d
      bestScore = score
    }
  })
  return best
}

async function buildPreviewForFile(file) {
  const ext = getExt(file.name)
  if (IMAGE_EXTS.has(ext)) {
    return {
      name: file.name,
      type: 'image',
      imageUrl: URL.createObjectURL(file),
      size: file.size,
    }
  }

  if (ext === 'csv' || ext === 'txt') {
    const text = await file.text()
    const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean)
    if (lines.length > 0) {
      const delimiter = detectDelimiter(lines[0])
      const headers = lines[0].split(delimiter).map((h) => h.trim().replace(/^"|"$/g, ''))
      const rows = lines.slice(1, 6).map((line) => {
        const values = line.split(delimiter).map((v) => v.trim().replace(/^"|"$/g, ''))
        return headers.reduce((acc, h, i) => {
          acc[h] = values[i] ?? ''
          return acc
        }, {})
      })
      return {
        name: file.name,
        type: 'table',
        headers,
        rows,
        rowCountPreview: Math.max(lines.length - 1, 0),
        size: file.size,
      }
    }
  }

  if (ext === 'xlsx' || ext === 'xls') {
    try {
      const data = await file.arrayBuffer()
      const workbook = XLSX.read(data)
      const firstSheetName = workbook.SheetNames[0]
      const worksheet = workbook.Sheets[firstSheetName]
      const json = XLSX.utils.sheet_to_json(worksheet, { header: 1 })
      
      if (json.length > 0) {
        const headers = json[0].map(h => String(h || ''))
        const rows = json.slice(1, 6).map(row => {
          return headers.reduce((acc, h, i) => {
            acc[h] = row[i] ?? ''
            return acc
          }, {})
        })
        return {
          name: file.name,
          type: 'table',
          headers,
          rows,
          rowCountPreview: json.length - 1,
          size: file.size,
        }
      }
    } catch (err) {
      console.error("Excel preview failed", err)
    }
  }

  if (ext === 'pdf') {
    return {
      name: file.name,
      type: 'pdf',
      url: URL.createObjectURL(file),
      size: file.size,
    }
  }

  return {
    name: file.name,
    type: 'meta',
    size: file.size,
    message: 'Preview not available before upload for this file type.',
  }
}

export default function Ingest() {
  const [files, setFiles] = useState([])
  const [localPreviews, setLocalPreviews] = useState([])
  const [uploading, setUploading] = useState(false)
  const [report, setReport] = useState(null)
  const [error, setError] = useState(null)
  const [voidInfo, setVoidInfo] = useState({ void_count: 0, void_tables: [] })

  const fetchVoid = async () => {
    try {
      const res = await axios.get('/api/ingest/void')
      setVoidInfo(res.data)
    } catch (err) {
      console.error("Failed to fetch void status", err)
    }
  }

  useEffect(() => {
    fetchVoid()
  }, [report])

  useEffect(() => {
    return () => {
      localPreviews.forEach((p) => {
        if (p.imageUrl) URL.revokeObjectURL(p.imageUrl)
      })
    }
  }, [localPreviews])

  const handleFileChange = async (e) => {
    const selected = Array.from(e.target.files || [])
    localPreviews.forEach((p) => {
      if (p.imageUrl) URL.revokeObjectURL(p.imageUrl)
    })
    setFiles(selected)
    setReport(null)
    setError(null)
    const previews = await Promise.all(selected.map(buildPreviewForFile))
    setLocalPreviews(previews)
  }

  const handleUpload = async () => {
    if (files.length === 0) return
    setUploading(true)
    setError(null)
    const formData = new FormData()
    files.forEach(file => formData.append('files', file))

    try {
      const response = await axios.post('/api/ingest/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      setReport(response.data)
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to connect to ingestion pipeline.")
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="ingest-page">
      <div className="page-header">
        <h2>📥 Data Ingestion Center</h2>
        <p>Batch upload PDF reports, Excel staff lists, or images to the multi-agent swarm.</p>
      </div>

      <div className="chart-grid" style={{ gridTemplateColumns: '2fr 1fr', gap: '20px' }}>
        {/* LEFT COLUMN: UPLOAD & PREVIEWS */}
        <div className="chart-panel" style={{ padding: '40px' }}>
          <div className={`upload-zone ${uploading ? 'uploading' : ''}`} style={{ border: '2px dashed var(--border)', borderRadius: '20px', padding: '40px', textAlign: 'center' }}>
            <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '20px' }}>
              <div style={{ position: 'relative' }}>
                <Box size={64} color="var(--violet-lt)" style={{ opacity: 0.3 }} />
                <Upload size={32} color="var(--violet-lt)" style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)' }} />
              </div>
            </div>
            
            <h3 style={{ fontSize: '20px', marginBottom: '8px' }}>Batch Ingestion Zone</h3>
            <p style={{ color: 'var(--text-3)', marginBottom: '32px', fontSize: '14px' }}>
              Select multiple documents to populate the university knowledge base.
            </p>
            
            <input 
              type="file" 
              multiple 
              onChange={handleFileChange} 
              id="fileInput" 
              style={{ display: 'none' }}
              disabled={uploading}
            />
            
            <div style={{ display: 'flex', gap: '16px', justifyContent: 'center' }}>
              <label htmlFor="fileInput" className="nav-item" style={{ 
                background: 'rgba(255,255,255,0.05)', color: 'var(--text-1)', border: '1px solid var(--border)', 
                borderRadius: '12px', cursor: 'pointer', display: 'inline-flex', padding: '12px 24px', fontWeight: 600
              }}>
                Browse Files
              </label>
              
              {files.length > 0 && (
                <button onClick={handleUpload} disabled={uploading} className="nav-item" style={{ 
                  background: 'var(--violet)', color: 'white', border: 'none', 
                  borderRadius: '12px', cursor: 'pointer', display: 'inline-flex', padding: '12px 24px', fontWeight: 700,
                  boxShadow: '0 4px 20px rgba(124,58,237,0.3)'
                }}>
                  {uploading ? <Loader2 className="spinner" /> : <Sparkles size={16} />}
                  {uploading ? 'Swarm Working...' : `Ingest Batch (${files.length} files)`}
                </button>
              )}
            </div>

            {files.length > 0 && (
              <div style={{ marginTop: '32px', textAlign: 'left', borderTop: '1px solid var(--border)', paddingTop: '20px' }}>
                <p style={{ fontSize: '11px', fontWeight: 800, color: 'var(--text-3)', textTransform: 'uppercase', marginBottom: '12px', letterSpacing: '0.05em' }}>Ready to Process</p>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '8px' }}>
                  {files.map(f => (
                    <div key={f.name} style={{ fontSize: '12px', color: 'var(--text-2)', display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 12px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid var(--border)' }}>
                      <FileText size={14} color="var(--cyan)" /> 
                      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{f.name}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {localPreviews.length > 0 && (
            <div style={{ marginTop: '40px' }}>
              <h4 style={{ marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                <FileText size={18} color="var(--violet-lt)" /> Input Previews
              </h4>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '20px' }}>
                {localPreviews.map((preview) => (
                  <div key={preview.name} className="chart-panel" style={{ padding: '16px' }}>
                    <div style={{ fontSize: '13px', fontWeight: 700, marginBottom: '12px', color: 'var(--violet-lt)', display: 'flex', justifyContent: 'space-between' }}>
                      <span>{preview.name}</span>
                      <span style={{ opacity: 0.5 }}>{(preview.size / 1024).toFixed(1)} KB</span>
                    </div>
                    {preview.type === 'image' && (
                      <img src={preview.imageUrl} alt={preview.name} style={{ width: '100%', maxHeight: '400px', borderRadius: '12px', objectFit: 'contain', background: '#0b1020' }} />
                    )}
                    {preview.type === 'pdf' && (
                      <iframe src={preview.url} title={preview.name} style={{ width: '100%', height: '500px', border: 'none', borderRadius: '12px', background: 'white' }} />
                    )}
                    {preview.type === 'table' && (
                      <div className="data-table-wrap" style={{ margin: 0 }}>
                        <table className="data-table" style={{ fontSize: '12px' }}>
                          <thead>
                            <tr>{preview.headers.map((h) => <th key={h}>{h}</th>)}</tr>
                          </thead>
                          <tbody>
                            {preview.rows.map((row, idx) => (
                              <tr key={idx}>
                                {preview.headers.map((h) => <td key={`${idx}-${h}`}>{row[h]}</td>)}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* RIGHT COLUMN: VOID MONITOR */}
        <div className="chart-panel" style={{ height: 'fit-content' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '20px' }}>
            <Zap size={20} color="var(--amber)" />
            <h3 style={{ margin: 0 }}>Database Void Monitor</h3>
          </div>
          
          <p style={{ color: 'var(--text-3)', fontSize: '13px', marginBottom: '24px' }}>
            These modules are currently empty. Populate them to unlock full KPI intelligence.
          </p>

          <div className="kpi-card" style={{ marginBottom: '24px', background: 'rgba(245,158,11,0.05)', borderColor: 'rgba(245,158,11,0.2)' }}>
            <div className="value" style={{ color: 'var(--amber)', fontSize: '32px' }}>{voidInfo.void_count}</div>
            <div className="label">Empty Data Modules</div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {voidInfo.void_tables.map(t => (
              <div key={t} style={{ 
                display: 'flex', alignItems: 'center', gap: '12px', 
                padding: '12px 16px', background: 'rgba(255,255,255,0.03)', 
                borderRadius: '10px', border: '1px solid var(--border)'
              }}>
                <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--amber)' }} />
                <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-2)', textTransform: 'capitalize' }}>{t}</span>
              </div>
            ))}
            {voidInfo.void_count === 0 && (
              <div style={{ textAlign: 'center', padding: '20px', color: 'var(--green)' }}>
                <CheckCircle2 size={32} style={{ marginBottom: '8px' }} />
                <p style={{ fontSize: '14px', fontWeight: 600 }}>System Fully Populated!</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {error && (
        <div style={{ 
          background: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--red)', 
          padding: '16px', borderRadius: '12px', display: 'flex', gap: '12px', color: 'var(--red)', marginTop: '20px'
        }}>
          <AlertCircle size={20} />
          <div>
            <strong style={{ display: 'block' }}>Pipeline Error</strong>
            <span style={{ fontSize: '13px' }}>{error}</span>
          </div>
        </div>
      )}

      {report && (
        <div className="report-container" style={{ marginTop: '28px' }}>
          <div className="chart-grid">
            <div className="chart-panel">
              <h3>⚡ Execution Report</h3>
              <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(2, 1fr)', marginBottom: '20px' }}>
                <div className="kpi-card" style={{ padding: '12px' }}>
                  <div className="value" style={{ fontSize: '20px', color: 'var(--cyan)' }}>{report.summary.rows_extracted}</div>
                  <div className="label">Rows Extracted</div>
                </div>
                <div className="kpi-card" style={{ padding: '12px' }}>
                  <div className="value" style={{ fontSize: '20px', color: 'var(--green)' }}>{report.summary.rows_valid}</div>
                  <div className="label">Valid Records</div>
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {Object.entries(report.phases).map(([phase, status]) => (
                  <div key={phase} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', padding: '8px', background: 'rgba(255,255,255,0.02)', borderRadius: '6px' }}>
                    <span style={{ textTransform: 'capitalize', color: 'var(--text-2)' }}>{phase}</span>
                    <span style={{ color: status === 'ok' ? 'var(--green)' : 'var(--amber)', fontWeight: 600 }}>
                      {status === 'ok' ? '✓' : status}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="chart-panel">
              <h3>📁 Processing Log</h3>
              <div className="data-table-wrap" style={{ background: 'transparent', border: 'none' }}>
                <table className="data-table" style={{ fontSize: '12px' }}>
                  <thead>
                    <tr><th>File</th><th>Type</th><th>Rows</th><th>Status</th></tr>
                  </thead>
                  <tbody>
                    {report.files.map((f, i) => (
                      <tr key={i}>
                        <td style={{ fontWeight: 500 }}>{f.name}</td>
                        <td><span className="pill pill-cyan">{f.type}</span></td>
                        <td>{f.rows_extracted}</td>
                        <td><span className={`pill ${f.status === 'ok' ? 'pill-green' : 'pill-red'}`}>{f.status}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
          

          <div className="chart-grid" style={{ marginTop: '20px' }}>
            <div className="chart-panel">
              <h3>🧾 Input Data Preview</h3>
              {Object.entries(report.preview?.input || {}).map(([fileName, tables]) => (
                <div key={fileName} style={{ marginBottom: '16px' }}>
                  <p className="table-meta" style={{ fontSize: '12px', fontWeight: 700 }}>{fileName}</p>
                  {tables.map((tbl, tIdx) => (
                    <div key={`${fileName}-${tIdx}`} className="data-table-wrap" style={{ marginBottom: '10px' }}>
                      <p className="table-meta">{tbl.table_name} · {tbl.row_count} rows</p>
                      <table className="data-table" style={{ fontSize: '11px' }}>
                        <thead>
                          <tr>{(tbl.headers || []).map((h) => <th key={h}>{h}</th>)}</tr>
                        </thead>
                        <tbody>
                          {(tbl.rows || []).map((row, rIdx) => (
                            <tr key={rIdx}>
                              {(tbl.headers || []).map((h) => <td key={h}>{String(row?.[h] ?? '')}</td>)}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ))}
                </div>
              ))}
            </div>

            <div className="chart-panel">
              <h3>🗂️ Database Snapshot</h3>
              {Object.entries(report.preview?.saved || {}).map(([tableName, rows]) => {
                const headers = rows.length > 0 ? Object.keys(rows[0]) : []
                return (
                  <div key={tableName} className="data-table-wrap" style={{ marginBottom: '16px' }}>
                    <p className="table-meta">{tableName}</p>
                    <table className="data-table" style={{ fontSize: '11px' }}>
                      <thead>
                        <tr>{headers.map((h) => <th key={h}>{h}</th>)}</tr>
                      </thead>
                      <tbody>
                        {rows.map((row, idx) => (
                          <tr key={idx}>
                            {headers.map((h) => <td key={h}>{String(row?.[h] ?? '')}</td>)}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
