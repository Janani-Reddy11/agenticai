import React, { useMemo, useState } from 'react'

const BACKEND = 'http://127.0.0.1:8000'

async function postJSON<T>(url: string, body: any): Promise<T> {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export default function App() {
  const [query, setQuery] = useState('')
  const [answer, setAnswer] = useState('')
  const [contexts, setContexts] = useState<{source: string, score?: number}[]>([])
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState('')

  const canAsk = useMemo(() => query.trim().length > 0 && !busy, [query, busy])

  const ask = async () => {
    if (!canAsk) return
    setBusy(true); setStatus('Asking...')
    try {
      const data = await postJSON<{answer: string, contexts: any[]}>(`${BACKEND}/chat`, { query, history: [] })
      setAnswer(data.answer || '')
      setContexts(data.contexts || [])
      setStatus('')
    } catch (e: any) {
      setAnswer(e.message || String(e))
      setContexts([])
      setStatus('')
    } finally {
      setBusy(false)
    }
  }

  const ingest = async () => {
    setBusy(true); setStatus('Ingesting...')
    try {
      const data = await postJSON<{ingested: number}>(`${BACKEND}/ingest`, {})
      setStatus(`Ingested ${data.ingested} chunks.`)
    } catch (e: any) {
      setStatus(e.message || String(e))
    } finally {
      setBusy(false)
    }
  }

  const upload = async (file: File | null) => {
    if (!file) return;
    setBusy(true); setStatus('Uploading...')
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await fetch(`${BACKEND}/upload`, { method: 'POST', body: form });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setStatus(`Uploaded ${data.uploaded} • chunks: ${data.chunks}`)
    } catch (e: any) {
      setStatus(e.message || String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div style={{ width: 'min(900px, 92vw)', margin: '0 auto', padding: '2rem' }}>
      <h1 style={{ fontSize: 40, fontWeight: 800, marginBottom: 20 }}>Gemini Agent</h1>
      <div style={{ display: 'flex', gap: 16, alignItems: 'stretch' }}>
        <textarea
          style={{
            flex: 1,
            height: 220,
            fontSize: 18,
            lineHeight: 1.4,
            color: '#e5e7eb',
            background: '#0f172a',
            border: '1px solid #334155',
            borderRadius: 12,
            padding: 16,
            outline: 'none',
          }}
          placeholder="Ask about your documents..."
          value={query}
          onChange={e => setQuery(e.target.value)}
        />
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <button
            onClick={ask}
            disabled={!canAsk}
            style={{
              padding: '12px 16px',
              fontSize: 16,
              fontWeight: 600,
              color: 'white',
              background: '#2563eb',
              border: 'none',
              borderRadius: 10,
              cursor: canAsk ? 'pointer' : 'not-allowed',
              opacity: canAsk ? 1 : 0.5,
            }}
          >
            Ask
          </button>
          <button
            onClick={ingest}
            disabled={busy}
            style={{
              padding: '12px 16px',
              fontSize: 16,
              fontWeight: 600,
              color: 'white',
              background: '#374151',
              border: 'none',
              borderRadius: 10,
              cursor: busy ? 'not-allowed' : 'pointer',
              opacity: busy ? 0.6 : 1,
            }}
          >
            Ingest
          </button>
          <label style={{
            display: 'inline-block',
            padding: '12px 16px',
            fontSize: 16,
            fontWeight: 600,
            color: 'white',
            background: '#16a34a',
            borderRadius: 10,
            cursor: 'pointer',
            textAlign: 'center'
          }}>
            Upload
            <input
              type="file"
              accept=".pdf,.txt"
              onChange={e => upload(e.target.files?.[0] ?? null)}
              style={{ display: 'none' }}
            />
          </label>
        </div>
      </div>
      <div style={{ color: '#9ca3af', marginTop: 10, minHeight: 24 }}>{status}</div>
      {answer && (
        <div style={{
          whiteSpace: 'pre-wrap',
          border: '1px solid #1f2937',
          background: '#0b1220',
          borderRadius: 12,
          padding: 18,
          marginTop: 16,
          boxShadow: '0 6px 20px rgba(0,0,0,0.35)'
        }}>
          {answer}
        </div>
      )}
      {!!contexts.length && (
        <div style={{ marginTop: 10, color: '#cbd5e1' }}>
          {contexts.map((c, i) => (
            <span key={i} style={{ background: '#1f2937', padding: '4px 8px', borderRadius: 6, marginRight: 6 }}>{c.source}</span>
          ))}
        </div>
      )}
    </div>
  )
}
