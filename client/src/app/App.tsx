import { Link, Navigate, NavLink, Route, Routes } from 'react-router'
import { CalendarScreen } from '../features/calendar/CalendarScreen'
import { TodayScreen } from '../features/today/TodayScreen'
import { NoteScreen } from '../features/note/NoteScreen'
import { RoutinesScreen } from '../features/routines/RoutinesScreen'
import { StorageScreen } from '../features/storage/StorageScreen'
import { UpdateBanner } from '../shared/pwa/UpdateBanner'

const PAGES = [
  { path: '/notes', label: 'Notes', Screen: NoteScreen },
  { path: '/today', label: 'Today', Screen: TodayScreen },
  { path: '/routines', label: 'Routines', Screen: RoutinesScreen },
  { path: '/calendar', label: 'Calendar', Screen: CalendarScreen },
  { path: '/storage', label: 'Storage', Screen: StorageScreen },
] as const

const FEEDBACK_EMAIL = 'khadarbashajilan001+kairos@gmail.com'
const FEEDBACK_SUBJECT = 'Kairos feedback'
const FEEDBACK_URL =
  'https://mail.google.com/mail/?view=cm&fs=1' +
  `&to=${encodeURIComponent(FEEDBACK_EMAIL)}` +
  `&su=${encodeURIComponent(FEEDBACK_SUBJECT)}`

export function App() {
  return (
    <>
      <nav className="nav" aria-label="Main navigation">
        {PAGES.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end
            className={item.path === '/storage' ? 'nav-end' : undefined}
          >
            {item.label}
          </NavLink>
        ))}
        <button
          type="button"
          onClick={() => window.open(FEEDBACK_URL, '_blank', 'noopener,noreferrer')}
        >
          Send feedback
        </button>
      </nav>
      <main className="main">
        <Routes>
          <Route path="/" element={<Navigate to="/notes" replace />} />
          {PAGES.map(({ path, Screen }) => (
            <Route key={path} path={path} element={<Screen />} />
          ))}
          <Route
            path="*"
            element={
              <div>
                <h1>Page not found</h1>
                <Link to="/notes">Open Notes</Link>
              </div>
            }
          />
        </Routes>
      </main>
      <UpdateBanner />
    </>
  )
}
