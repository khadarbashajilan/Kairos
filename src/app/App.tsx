import { useState } from 'react'
import { CalendarScreen } from '../features/calendar/CalendarScreen'
import { TodayScreen } from '../features/daily/TodayScreen'
import { NoteScreen } from '../features/note/NoteScreen'
import { RoutinesScreen } from '../features/routines/RoutinesScreen'
import { StorageScreen } from '../features/storage/StorageScreen'
import { UpdateBanner } from '../shared/pwa/UpdateBanner'

const VIEWS = [
  { id: 'note', label: 'Notes', Screen: NoteScreen },
  { id: 'today', label: 'Today', Screen: TodayScreen },
  { id: 'routines', label: 'Routines', Screen: RoutinesScreen },
  { id: 'calendar', label: 'Calendar', Screen: CalendarScreen },
  { id: 'storage', label: 'Storage', Screen: StorageScreen },
] as const

const FEEDBACK_EMAIL = 'khadarbashajilan001+kairos@gmail.com'
const FEEDBACK_SUBJECT = 'Kairos feedback'
const FEEDBACK_URL =
  'https://mail.google.com/mail/?view=cm&fs=1' +
  `&to=${encodeURIComponent(FEEDBACK_EMAIL)}` +
  `&su=${encodeURIComponent(FEEDBACK_SUBJECT)}`

export function App() {
  const [view, setView] = useState<(typeof VIEWS)[number]>(VIEWS[0])
  const Screen = view.Screen

  return (
    <>
      <nav className="nav">
        {VIEWS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={item.id === 'storage' ? 'nav-end' : undefined}
            aria-current={view.id === item.id ? 'page' : undefined}
            onClick={() => setView(item)}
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
      <main className="main">
        <Screen />
      </main>
      <UpdateBanner />
    </>
  )
}
