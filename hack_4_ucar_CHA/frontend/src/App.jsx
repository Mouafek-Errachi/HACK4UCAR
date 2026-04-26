import { useEffect, useMemo, useState } from "react";
import { jsPDF } from "jspdf";
import html2canvas from "html2canvas";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import "./styles.css";

const CHART_TYPES = ["line", "area", "bar", "composed"];
const COLORS = ["#3b82f6", "#ef4444", "#10b981", "#8b5cf6", "#f59e0b", "#06b6d4"];

function formatNumber(value, unit = "") {
  if (value === null || value === undefined) return "-";
  const formatted = Number(value).toLocaleString(undefined, { maximumFractionDigits: 1 });
  return unit ? `${formatted}${unit}` : formatted;
}

function renderChart(chartType, data, metrics) {
  const common = (
    <>
      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
      <XAxis dataKey="period" stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
      <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
      <Tooltip 
        contentStyle={{ backgroundColor: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }}
        itemStyle={{ color: '#f3f4f6' }}
      />
      <Legend iconType="circle" wrapperStyle={{ paddingTop: '20px' }} />
    </>
  );

  if (chartType === "area") {
    return (
      <AreaChart data={data}>
        {common}
        {metrics.map((metric, idx) => (
          <Area
            key={metric.key}
            type="monotone"
            dataKey={metric.key}
            stroke={COLORS[idx % COLORS.length]}
            fill={COLORS[idx % COLORS.length]}
            fillOpacity={0.1}
            strokeWidth={3}
          />
        ))}
      </AreaChart>
    );
  }
  if (chartType === "bar") {
    return (
      <BarChart data={data}>
        {common}
        {metrics.map((metric, idx) => (
          <Bar key={metric.key} dataKey={metric.key} fill={COLORS[idx % COLORS.length]} radius={[4, 4, 0, 0]} />
        ))}
      </BarChart>
    );
  }
  if (chartType === "composed") {
    const [first, ...rest] = metrics;
    return (
      <ComposedChart data={data}>
        {common}
        {first ? <Bar dataKey={first.key} fill={COLORS[0]} radius={[4, 4, 0, 0]} /> : null}
        {rest.map((metric, idx) => (
          <Line
            key={metric.key}
            type="monotone"
            dataKey={metric.key}
            stroke={COLORS[(idx + 1) % COLORS.length]}
            strokeWidth={3}
            dot={{ r: 4, fill: COLORS[(idx + 1) % COLORS.length], strokeWidth: 2, stroke: '#0b0f1a' }}
          />
        ))}
      </ComposedChart>
    );
  }
  return (
    <LineChart data={data}>
      {common}
      {metrics.map((metric, idx) => (
        <Line
          key={metric.key}
          type="monotone"
          dataKey={metric.key}
          stroke={COLORS[idx % COLORS.length]}
          strokeWidth={3}
          dot={{ r: 4, fill: COLORS[idx % COLORS.length], strokeWidth: 2, stroke: '#0b0f1a' }}
        />
      ))}
    </LineChart>
  );
}

export default function App() {
  const [payload, setPayload] = useState(null);
  const [realtime, setRealtime] = useState({ series: [] });
  const [error, setError] = useState("");
  const [activeAxis, setActiveAxis] = useState("academic");
  const [showChat, setShowChat] = useState(false);
  const [chartModes, setChartModes] = useState({});
  const [recommendationsLoading, setRecommendationsLoading] = useState(false);
  const [reportLoading, setReportLoading] = useState(false);
  const [ranking, setRanking] = useState(null);
  const [rankingLoading, setRankingLoading] = useState(false);

  useEffect(() => {
    setRankingLoading(true);
    fetch("/api/ranking")
      .then(res => res.json())
      .then(data => {
        setRanking(data);
        setRankingLoading(false);
      })
      .catch(err => {
        console.error("Error fetching ranking:", err);
        setRankingLoading(false);
      });
  }, []);

  useEffect(() => {
    let alive = true;
    async function refreshInsights() {
      try {
        const response = await fetch("/api/insights");
        if (!response.ok) throw new Error("API request failed");
        const data = await response.json();
        if (!alive) return;
        setPayload(data);
        setError("");
      } catch (err) {
        if (!alive) return;
        setError(err instanceof Error ? err.message : "Dashboard error");
      }
    }
    refreshInsights();
    const timer = setInterval(refreshInsights, 30000);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    let alive = true;
    async function refreshRealtime() {
      try {
        const response = await fetch("/api/realtime/energy");
        if (!response.ok) throw new Error("Realtime API request failed");
        const data = await response.json();
        if (alive) setRealtime(data);
      } catch {
        if (alive) setRealtime({ series: [] });
      }
    }
    refreshRealtime();
    const timer = setInterval(refreshRealtime, 15000);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, []);

  const axisEntries = useMemo(() => Object.entries(payload?.axis_details ?? {}), [payload]);
  useEffect(() => {
    if (!activeAxis && axisEntries.length > 0) setActiveAxis(axisEntries[0][0]);
  }, [activeAxis, axisEntries]);

  const axis = payload?.axis_details?.[activeAxis];
  const anomalies = (payload?.anomalies ?? []).filter((item) => item.axis === activeAxis);
  const recommendations = (payload?.recommendations ?? []).filter((item) => item.axis === activeAxis || item.axis === "strategic");
  
  const generateRecommendations = async () => {
    setRecommendationsLoading(true);
    try {
      const response = await fetch(`/api/recommendations/generate?axis=${activeAxis}`);
      if (!response.ok) throw new Error("Failed to generate recommendations");
      const data = await response.json();
      setPayload(prev => prev ? { ...prev, recommendations: data.recommendations, agent_analysis: data.agent_analysis } : prev);
    } catch (err) {
      console.error("Error generating recommendations:", err);
    } finally {
      setRecommendationsLoading(false);
    }
  };

  const generatePDFReport = async () => {
    setReportLoading(true);
    try {
      const response = await fetch(`/api/report/summary?axis=${activeAxis}`);
      const data = await response.json();
      const summaryText = data.summary || "Aucun résumé généré.";
      const dashboardElement = document.querySelector('.main-content');
      const canvas = await html2canvas(dashboardElement, { scale: 2, backgroundColor: '#0b0f1a' });
      const imgData = canvas.toDataURL('image/png');
      const pdf = new jsPDF('p', 'mm', 'a4');
      const pdfWidth = pdf.internal.pageSize.getWidth();
      pdf.setFontSize(20);
      pdf.text(`Rapport HACK4UCAR - ${axis?.label || activeAxis}`, 15, 20);
      pdf.setFontSize(10);
      const splitText = pdf.splitTextToSize(summaryText, pdfWidth - 30);
      pdf.text(splitText, 15, 30);
      const imgProps = pdf.getImageProperties(imgData);
      const imgHeight = (imgProps.height * (pdfWidth - 30)) / imgProps.width;
      pdf.addImage(imgData, 'PNG', 15, 35 + (splitText.length * 5), pdfWidth - 30, imgHeight);
      pdf.save(`Rapport_${activeAxis}.pdf`);
    } catch (err) {
      console.error("Erreur PDF:", err);
    } finally {
      setReportLoading(false);
    }
  };

  if (error) return <div className="status error">Dashboard error: {error}</div>;
  if (!payload || !axis) return <div className="status loading">Initializing Command Center...</div>;

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="logo-area">
          <div className="logo-icon">H4</div>
          <span className="logo-text">UCAR COMMAND</span>
        </div>
            <nav className="sidebar-nav">
          <div className="sidebar-label">AI Assistant</div>
          <div 
            className={`nav-item ${showChat ? 'active' : ''}`}
            onClick={() => setShowChat(true)}
          >
            <span style={{ fontSize: '1.2rem' }}>🤖</span>
            AI Data Chat
          </div>

          <div className="sidebar-label" style={{ marginTop: '1.5rem' }}>Strategic Axes</div>
          {axisEntries.map(([key, value]) => (
            <div 
              key={key} 
              className={`nav-item ${!showChat && key === activeAxis ? 'active' : ''}`}
              onClick={() => { setActiveAxis(key); setShowChat(false); }}
            >
              <span style={{ fontSize: '1.2rem' }}>
                {key === 'academic' ? '🎓' : 
                 key === 'finance' ? '💰' : 
                 key === 'esg' ? '🌱' : 
                 key === 'hr' ? '👥' : 
                 key === 'research' ? '🔬' : 
                 key === 'infrastructure' ? '🏢' : 
                 key === 'employment' ? '💼' : 
                 key === 'iso' ? '🏆' : '📊'}
              </span>
              {value.label}
              {key === 'iso' && <span style={{ marginLeft: 'auto', backgroundColor: '#ef4444', color: '#fff', fontSize: '0.6rem', padding: '2px 6px', borderRadius: '4px', fontWeight: 'bold' }}>NEW</span>}
            </div>
          ))}
        </nav>

        <div style={{ marginTop: 'auto', padding: '1rem', background: 'rgba(255,255,255,0.03)', borderRadius: '12px' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>System Status</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.8rem' }}>
             <div style={{ width: '8px', height: '8px', background: '#10b981', borderRadius: '50%' }}></div>
             Active Agents Connected
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content animate-fade">
        {showChat ? (
          <div style={{ height: 'calc(100vh - 40px)', width: '100%', borderRadius: '16px', overflow: 'hidden', border: '1px solid var(--border)' }}>
            <iframe 
              src="/chatbot/" 
              style={{ width: '100%', height: '100%', border: 'none' }} 
              title="AI Chatbot"
            />
          </div>
        ) : (
          <>
            <header className="header">
              <div className="header-title">
                <h1>{axis.label}</h1>
                <div className="header-meta">
                  Faculty Intelligence Engine • Last updated {new Date(payload.generated_at).toLocaleTimeString()}
                </div>
              </div>
              <div style={{ display: 'flex', gap: '1rem' }}>
                <button className="btn-outline" onClick={generatePDFReport} disabled={reportLoading}>
                  {reportLoading ? "Exporting..." : "Export Report"}
                </button>
                <button className="btn-primary" onClick={generateRecommendations} disabled={recommendationsLoading}>
                  {recommendationsLoading ? "Analyzing..." : "Run AI Agents"}
                </button>
              </div>
            </header>

        {/* Global Ranking Widget */}
        {ranking && (
          <section className="glass-panel" style={{ marginBottom: '2.5rem', borderLeft: '4px solid #fbbf24' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
               <div>
                  <h2 style={{ fontSize: '1.5rem', fontFamily: 'var(--font-heading)', color: '#fbbf24', marginBottom: '0.5rem' }}>
                    🏆 Rang National : #{ranking.predicted_rank}
                  </h2>
                  <p style={{ color: '#cbd5e1', fontSize: '0.95rem', maxWidth: '800px', lineHeight: '1.6' }}>
                    {ranking.explanation}
                  </p>
               </div>
               <div style={{ textAlign: 'right' }}>
                  <div style={{ color: '#94a3b8', fontSize: '0.7rem', fontWeight: 'bold', textTransform: 'uppercase', marginBottom: '0.5rem' }}>ML Confidence</div>
                  <div style={{ fontSize: '1.25rem', fontWeight: 'bold', color: '#10b981' }}>High (94%)</div>
               </div>
            </div>
          </section>
        )}

        {/* KPI Cards Grid */}
        <section className="kpi-grid">
          {axis.metrics.map((metric) => (
            <article className="glass-panel kpi-card" key={metric.key}>
              <div className="kpi-label">{metric.label}</div>
              <div className="kpi-value">{formatNumber(metric.latest, metric.unit)}</div>
              {metric.delta_pct !== null && (
                <div className={`kpi-delta ${metric.delta_pct >= 0 ? 'up' : 'down'}`}>
                  {metric.delta_pct >= 0 ? '▲' : '▼'} {Math.abs(metric.delta_pct)}% vs previous
                </div>
              )}
            </article>
          ))}
        </section>

        {/* Main Dashboard Grid */}
        <div className="grid-2col">
          {/* Charts Section */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            {axis.chart_groups.map((group) => {
              const modeKey = `${activeAxis}:${group.title}`;
              const chartType = chartModes[modeKey] ?? group.chart_type;
              return (
                <article className="glass-panel" key={group.title}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1rem' }}>
                    <h3 className="section-title" style={{ marginBottom: 0 }}>{group.title}</h3>
                    <select 
                      className="btn-outline" 
                      style={{ padding: '0.25rem 0.5rem', fontSize: '0.75rem' }}
                      value={chartType}
                      onChange={(e) => setChartModes(p => ({ ...p, [modeKey]: e.target.value }))}
                    >
                      {CHART_TYPES.map(t => <option key={t} value={t}>{t.toUpperCase()}</option>)}
                    </select>
                  </div>
                  <ResponsiveContainer width="100%" height={260}>
                    {renderChart(chartType, axis.series, group.metrics)}
                  </ResponsiveContainer>
                </article>
              );
            })}
          </div>

          {/* AI & Anomaly Section */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            {/* ISO Specific UI */}
            {activeAxis === "iso" && (
              <article className="glass-panel iso-panel">
                <h3 className="section-title">Certification Roadmap</h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                   {['ISO 9001', 'ISO 21001', 'ISO 14001'].map((iso, idx) => (
                     <div key={iso} className="iso-track-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 'bold' }}>
                          <span>{iso}</span>
                          <span style={{ color: '#fbbf24' }}>{axis.metrics[idx]?.latest || 0}%</span>
                        </div>
                        <div className="progress-bar">
                          <div className="progress-fill" style={{ width: `${axis.metrics[idx]?.latest || 0}%` }}></div>
                        </div>
                     </div>
                   ))}
                </div>
              </article>
            )}

            {/* Recommendations */}
            <article className="glass-panel insight-panel">
              <h3 className="section-title">AI Recommendations</h3>
              {recommendations.length > 0 ? (
                recommendations.map((rec, idx) => (
                  <div key={idx} className="recommendation-item">
                    <span className={`priority-tag priority-${rec.priority || 'medium'}`}>{rec.priority}</span>
                    <strong style={{ display: 'block', margin: '0.5rem 0' }}>{rec.title}</strong>
                    <p style={{ fontSize: '0.85rem', color: '#94a3b8', lineHeight: '1.5' }}>{rec.details}</p>
                  </div>
                ))
              ) : (
                <div style={{ textAlign: 'center', padding: '2rem', color: '#475569' }}>
                   Click "Run AI Agents" to generate deep insights.
                </div>
              )}
            </article>

            {/* Anomalies */}
            {anomalies.length > 0 && (
              <article className="glass-panel" style={{ borderLeft: '4px solid #ef4444' }}>
                <h3 className="section-title">Detected Anomalies</h3>
                {anomalies.map((ano, idx) => (
                  <div key={idx} style={{ marginBottom: '1rem', paddingBottom: '1rem', borderBottom: idx < anomalies.length - 1 ? '1px solid var(--border)' : 'none' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
                      <strong style={{ color: '#ef4444' }}>{ano.metric}</strong>
                      <span style={{ color: '#94a3b8' }}>{ano.period}</span>
                    </div>
                    <p style={{ fontSize: '0.8rem', marginTop: '0.25rem' }}>
                      Value: {ano.value} (Expected ~{ano.predicted})
                    </p>
                  </div>
                ))}
              </article>
            )}
          </div>
        </div>
        </>
        )}
      </main>
    </div>
  );
}
