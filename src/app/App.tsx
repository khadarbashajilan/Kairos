import { useState, type ReactNode } from 'react'
import { UpdateBanner } from '../shared/pwa/UpdateBanner'
import { CalendarScreen } from '../screens/CalendarScreen'
import { NoteScreen } from '../screens/NoteScreen'
import { StorageScreen } from '../screens/StorageScreen'
import { TodayScreen } from '../screens/TodayScreen'

type View = 'today' | 'calendar' | 'note' | 'storage'

const VIEWS: Array<{ id: View; label: string; alignEnd?: boolean }> = [
  { id: 'note', label: 'Note' },
  { id: 'today', label: 'Today' },
  { id: 'calendar', label: 'Calendar' },
  { id: 'storage', label: 'Storage', alignEnd: true },
]

const SCREENS: Record<View, ReactNode> = {
  today: <TodayScreen />,
  calendar: <CalendarScreen />,
  note: <NoteScreen />,
  storage: <StorageScreen />,
}

const FEEDBACK_EMAIL = 'khadarbashajilan001+kairos@gmail.com'
const FEEDBACK_SUBJECT = 'Kairos feedback'
const FEEDBACK_URL =
  'https://mail.google.com/mail/?view=cm&fs=1' +
  `&to=${encodeURIComponent(FEEDBACK_EMAIL)}` +
  `&su=${encodeURIComponent(FEEDBACK_SUBJECT)}`

export function App() {
  const [view, setView] = useState<View>('today')

  return (
    <>
      <nav className="nav">
        {VIEWS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={item.alignEnd ? 'nav-end' : undefined}
            aria-current={view === item.id ? 'page' : undefined}
            onClick={() => setView(item.id)}
          >
            {item.label}
          </button>
        ))}
        <button
          type="button"
          onClick={() => window.open(FEEDBACK_URL, '_blank', 'noopener,noreferrer')}
        >
          Send feedback
        </button>
      </nav>
      <main className="main">{SCREENS[view]}</main>
      <UpdateBanner />
    </>
  )
}
