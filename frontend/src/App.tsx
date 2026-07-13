import { useState } from 'react'
import type { FormEvent } from 'react'
import './App.css'

type Step = {
  agent: string
  message: string
  status: string
}

function App() {
  const [prompt, setPrompt] = useState('Design a secure multi-tenant SaaS platform for analytics')
  const [steps, setSteps] = useState<Step[]>([])
  const [diagram, setDiagram] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submitPrompt = async (event: FormEvent) => {
    event.preventDefault()
    setLoading(true)
    setError(null)
    setSteps([])
    setDiagram(null)

    try {
      const response = await fetch('http://localhost:8000/design/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt, context: 'Produce a practical architecture with resilience.' }),
      })

      if (!response.ok) {
        throw new Error('Request failed')
      }

      const reader = response.body?.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      if (!reader) {
        throw new Error('No response stream available')
      }

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const parts = buffer.split('\n\n')
        buffer = parts.pop() ?? ''

        for (const part of parts) {
          const line = part.trim()
          if (!line.startsWith('data:')) continue
          const payload = JSON.parse(line.replace('data:', '').trim())
          if (payload.type === 'architecture-diagram') {
            setDiagram(payload.image)
          } else {
            setSteps((current) => [...current, payload])
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="hero-card">
        <div>
          <p className="eyebrow">AI System Design Studio</p>
          <h1>Architect + Reviewer agents for system design</h1>
          <p className="hero-copy">
            Describe a platform, and the agents will stream their reasoning while producing an architecture diagram.
          </p>
        </div>
        <form onSubmit={submitPrompt} className="prompt-form">
          <textarea
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            rows={5}
            placeholder="Describe the system you want to architect"
          />
          <button type="submit" disabled={loading}>
            {loading ? 'Generating…' : 'Generate architecture'}
          </button>
        </form>
      </header>

      {error ? <div className="status-card error">{error}</div> : null}

      <main className="content-grid">
        <section className="panel">
          <h2>Agent stream</h2>
          <div className="timeline">
            {steps.length === 0 && !loading ? (
              <p className="muted">Submit a prompt to see the architect and reviewer steps here.</p>
            ) : null}
            {steps.map((step, index) => (
              <div key={`${step.agent}-${index}`} className="timeline-item">
                <div className="dot" />
                <div>
                  <strong>{step.agent}</strong>
                  <p>{step.message}</p>
                </div>
              </div>
            ))}
            {loading ? <p className="muted">Streaming updates…</p> : null}
          </div>
        </section>

        <section className="panel">
          <h2>Architecture diagram</h2>
          {diagram ? (
            <img src={diagram} alt="Architecture diagram" className="diagram" />
          ) : (
            <div className="placeholder">The final architecture image will appear here.</div>
          )}
        </section>
      </main>
    </div>
  )
}

export default App
