import { useState, useRef, useEffect } from 'react'

const API = 'http://localhost:3001/api/chat'

// Simple markdown-to-html for bold and bullet points
function renderMarkdown(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n• /g, '\n<span style="margin-left:4px">• </span>')
    .replace(/\n/g, '<br/>')
}

const SUGGESTIONS = [
  'Tell me about ENSTAB',
  'How many students does UCAR have?',
  'Show me the budget overview',
  'What research projects are active?',
  'List all partnerships',
  'ESG & sustainability data',
]

export default function ChatBot() {
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState([
    { role: 'bot', content: "Hello! 👋 I'm the **UCAR Nexus Assistant**. I can help you explore data about the University of Carthage's faculties, students, budgets, research, partnerships, and more.\n\nWhat would you like to know?" }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const listRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight
  }, [messages])

  useEffect(() => {
    if (open && inputRef.current) inputRef.current.focus()
  }, [open])

  const send = async () => {
    const msg = input.trim()
    if (!msg || loading) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: msg }])
    setLoading(true)

    try {
      const history = messages.filter(m => m.role !== 'system').map(m => ({
        role: m.role === 'bot' ? 'model' : 'user',
        content: m.content,
      }))
      const res = await fetch(API, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: msg, history: history.slice(-8) }),
      })
      const data = await res.json()
      setMessages(prev => [...prev, { role: 'bot', content: data.reply || 'Sorry, I could not process that.', engine: data.engine }])
    } catch {
      setMessages(prev => [...prev, { role: 'bot', content: 'Connection error. Make sure the backend server is running on port 3001.' }])
    } finally {
      setLoading(false)
    }
  }

  const handleSuggestion = (s) => {
    setInput(s)
    setTimeout(() => { setInput(s); send() }, 50)
  }

  return (
    <>
      {/* Floating Button */}
      <button onClick={() => setOpen(!open)} id="chatbot-fab" style={{
        position: 'fixed', bottom: 24, right: 24, zIndex: 1000,
        width: 56, height: 56, borderRadius: '50%',
        background: 'linear-gradient(135deg, #4f9cf9 0%, #8b5cf6 100%)',
        border: 'none', cursor: 'pointer',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        boxShadow: '0 4px 24px rgba(79,156,249,0.35)',
        transition: 'transform 0.2s, box-shadow 0.2s',
        transform: open ? 'scale(0.9) rotate(90deg)' : 'scale(1)',
      }}
        onMouseEnter={e => { e.target.style.transform = open ? 'scale(0.95) rotate(90deg)' : 'scale(1.1)'; e.target.style.boxShadow = '0 6px 32px rgba(79,156,249,0.5)' }}
        onMouseLeave={e => { e.target.style.transform = open ? 'scale(0.9) rotate(90deg)' : 'scale(1)'; e.target.style.boxShadow = '0 4px 24px rgba(79,156,249,0.35)' }}
      >
        <span style={{ fontSize: 24, color: '#fff', lineHeight: 1 }}>{open ? '✕' : '💬'}</span>
      </button>

      {/* Chat Window */}
      {open && (
        <div style={{
          position: 'fixed', bottom: 92, right: 24, zIndex: 999,
          width: 380, height: 520,
          background: '#0d1117', border: '1px solid rgba(79,156,249,0.2)',
          borderRadius: 16, display: 'flex', flexDirection: 'column',
          boxShadow: '0 12px 48px rgba(0,0,0,0.6), 0 0 0 1px rgba(79,156,249,0.1)',
          animation: 'chatOpen 0.25s ease',
          overflow: 'hidden',
        }}>
          <style>{`
            @keyframes chatOpen { from { opacity:0; transform:translateY(20px) scale(0.95); } to { opacity:1; transform:translateY(0) scale(1); } }
            #chat-list::-webkit-scrollbar { width: 4px; }
            #chat-list::-webkit-scrollbar-track { background: transparent; }
            #chat-list::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 4px; }
          `}</style>

          {/* Header */}
          <div style={{
            padding: '14px 16px',
            background: 'linear-gradient(135deg, rgba(79,156,249,0.15) 0%, rgba(139,92,246,0.15) 100%)',
            borderBottom: '1px solid rgba(79,156,249,0.15)',
            display: 'flex', alignItems: 'center', gap: 10,
          }}>
            <div style={{
              width: 36, height: 36, borderRadius: 10,
              background: 'linear-gradient(135deg, #4f9cf9, #8b5cf6)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontSize: 18,
            }}>🤖</div>
            <div>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#e2e8f0' }}>UCAR Nexus Assistant</div>
              <div style={{ fontSize: 10, color: '#64748b' }}>Powered by Gemini AI + Live Data</div>
            </div>
            <div style={{
              marginLeft: 'auto', width: 8, height: 8, borderRadius: '50%',
              background: '#34d399', boxShadow: '0 0 6px #34d399',
            }} />
          </div>

          {/* Messages */}
          <div id="chat-list" ref={listRef} style={{
            flex: 1, overflowY: 'auto', padding: '12px 14px',
            display: 'flex', flexDirection: 'column', gap: 10,
          }}>
            {messages.map((m, i) => (
              <div key={i} style={{
                display: 'flex',
                justifyContent: m.role === 'user' ? 'flex-end' : 'flex-start',
              }}>
                <div style={{
                  maxWidth: '85%',
                  padding: '10px 14px',
                  borderRadius: m.role === 'user' ? '14px 14px 4px 14px' : '14px 14px 14px 4px',
                  background: m.role === 'user'
                    ? 'linear-gradient(135deg, #4f9cf9, #6366f1)'
                    : 'rgba(255,255,255,0.06)',
                  border: m.role === 'user' ? 'none' : '1px solid rgba(255,255,255,0.06)',
                  fontSize: 12.5,
                  lineHeight: 1.6,
                  color: m.role === 'user' ? '#fff' : '#cbd5e1',
                  wordBreak: 'break-word',
                }}>
                  <div dangerouslySetInnerHTML={{ __html: renderMarkdown(m.content) }} />
                  {m.engine && (
                    <div style={{ fontSize: 9, color: 'rgba(255,255,255,0.3)', marginTop: 4, textAlign: 'right' }}>
                      via {m.engine}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
                <div style={{
                  padding: '10px 18px', borderRadius: '14px 14px 14px 4px',
                  background: 'rgba(255,255,255,0.06)',
                  border: '1px solid rgba(255,255,255,0.06)',
                }}>
                  <div style={{ display: 'flex', gap: 4, alignItems: 'center' }}>
                    {[0, 1, 2].map(d => (
                      <div key={d} style={{
                        width: 6, height: 6, borderRadius: '50%',
                        background: '#64748b',
                        animation: `bounce 1.2s ${d * 0.15}s infinite`,
                      }} />
                    ))}
                  </div>
                  <style>{`@keyframes bounce { 0%,80%,100% { transform:translateY(0) } 40% { transform:translateY(-6px) } }`}</style>
                </div>
              </div>
            )}

            {/* Suggestions only when first message */}
            {messages.length === 1 && !loading && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 4 }}>
                {SUGGESTIONS.map((s, i) => (
                  <button key={i} onClick={() => { setInput(s); setTimeout(send, 50) }} style={{
                    padding: '5px 12px', borderRadius: 20,
                    background: 'rgba(79,156,249,0.08)', border: '1px solid rgba(79,156,249,0.2)',
                    color: '#4f9cf9', fontSize: 11, cursor: 'pointer',
                    fontFamily: 'Inter, sans-serif', transition: 'all 0.15s',
                  }}
                    onMouseEnter={e => { e.target.style.background = 'rgba(79,156,249,0.15)' }}
                    onMouseLeave={e => { e.target.style.background = 'rgba(79,156,249,0.08)' }}
                  >{s}</button>
                ))}
              </div>
            )}
          </div>

          {/* Input */}
          <div style={{
            padding: '10px 12px', borderTop: '1px solid rgba(255,255,255,0.06)',
            display: 'flex', gap: 8,
          }}>
            <input ref={inputRef} value={input} onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && send()}
              placeholder="Ask about faculties, students, research…"
              style={{
                flex: 1, padding: '10px 14px', borderRadius: 12,
                background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)',
                color: '#e2e8f0', fontSize: 13,
                fontFamily: 'Inter, sans-serif',
                outline: 'none',
              }}
              onFocus={e => e.target.style.borderColor = 'rgba(79,156,249,0.4)'}
              onBlur={e => e.target.style.borderColor = 'rgba(255,255,255,0.08)'}
            />
            <button onClick={send} disabled={loading || !input.trim()} style={{
              width: 40, height: 40, borderRadius: 12,
              background: input.trim() ? 'linear-gradient(135deg, #4f9cf9, #6366f1)' : 'rgba(255,255,255,0.04)',
              border: 'none', cursor: input.trim() ? 'pointer' : 'default',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontSize: 16, transition: 'all 0.2s',
              opacity: loading ? 0.5 : 1,
            }}>
              <span style={{ color: '#fff' }}>➤</span>
            </button>
          </div>
        </div>
      )}
    </>
  )
}
