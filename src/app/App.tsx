import { useState } from 'react'
import { CalendarScreen } from '../screens/CalendarScreen'
import { TodayScreen } from '../screens/TodayScreen'

type View = 'today' | 'calendar'

const VIEWS: Array<{ id: View; label: string }> = [
  { id: 'today', label: 'Today' },
  { id: 'calendar', label: 'Calendar' },
]

export function App() {
  const [view, setView] = useState<View>('today')

  return (
    <>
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
        {view === 'today' ? <TodayScreen /> : <CalendarScreen />}
      </main>
    </>
  )
}
