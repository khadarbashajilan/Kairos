import { useState, type ReactNode } from 'react'
import { CalendarScreen } from '../screens/CalendarScreen'
import { NoteScreen } from '../screens/NoteScreen'
import { TodayScreen } from '../screens/TodayScreen'

type View = 'today' | 'calendar' | 'note'

const VIEWS: Array<{ id: View; label: string }> = [
  { id: 'today', label: 'Today' },
  { id: 'calendar', label: 'Calendar' },
  { id: 'note', label: 'Note' },
]

const SCREENS: Record<View, ReactNode> = {
  today: <TodayScreen />,
  calendar: <CalendarScreen />,
  note: <NoteScreen />,
}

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
      <main className="main">{SCREENS[view]}</main>
    </>
  )
}
