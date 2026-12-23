import { useEffect, useState } from 'react'
import {
  Activity,
  CircleCheck,
  CircleAlert,
} from 'lucide-react'

function App() {
  const [status, setStatus] = useState('loading')

  useEffect(() => {
    async function checkBackend() {
      try {
        const response = await fetch('/api/health')

        if (!response.ok) {
          throw new Error('Backend unavailable')
        }

        const data = await response.json()

        if (data.status === 'ok') {
          setStatus('connected')
        } else {
          setStatus('error')
        }
      } catch {
        setStatus('error')
      }
    }

    checkBackend()
  }, [])

  return (
    <main className="min-h-screen flex items-center justify-center p-6">
      <section className="w-full max-w-lg rounded-2xl border border-slate-700 bg-slate-800 p-8 shadow-xl">

        <div className="flex items-center gap-3 mb-4">
          <Activity className="text-emerald-400" size={32} />

          <h1 className="text-3xl font-bold">
            Krikbuzz Live
          </h1>
        </div>

        <p className="text-slate-400 mb-8">
          Your real-time AI-powered cricket match centre.
        </p>

        <div
          role="status"
          aria-live="polite"
          className="rounded-xl bg-slate-900 p-4"
        >
          {status === 'loading' && (
            <p className="text-yellow-400">
              Connecting to backend...
            </p>
          )}

          {status === 'connected' && (
            <div className="flex items-center gap-2 text-emerald-400">
              <CircleCheck size={20} />
              <span>Backend connected successfully</span>
            </div>
          )}

          {status === 'error' && (
            <div className="flex items-center gap-2 text-red-400">
              <CircleAlert size={20} />
              <span>Unable to connect to backend</span>
            </div>
          )}
        </div>

      </section>
    </main>
  )
}

export default App