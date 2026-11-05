import { useState } from 'react'
import { TodayScreen } from '../screens/TodayScreen'

type View = 'today' | 'timeline' | 'all' | 'settings'

const VIEWS: Array<{ id: View; label: string }> = [
  { id: 'today', label: 'Today' },
  { id: 'timeline', label: 'Timeline' },
  { id: 'all', label: 'All' },
  { id: 'settings', label: 'Settings' },
]

export function App() {
  const [view, setView] = useState<View>('today')

  return (
    <div className="shell">
      <nav className="nav">
        {VIEWS.map((item) => (
          <button
            key={item.id}
            type="button"
            aria-current={view === item.id ? 'page' : undefined}
            onClick={() => setView(item.id)}
          >
            {item.label}
          </button>
        ))}
      </nav>
      <main className="main">
        {view === 'today' ? <TodayScreen /> : <p className="muted">Coming in a later feature.</p>}
      </main>
    </div>
  )
}
