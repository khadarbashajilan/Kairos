import { DailyList } from '../features/daily/DailyList'
import { NoteCard } from '../features/note/NoteCard'
import { useTodayKey } from '../shared/clock/useTodayKey'

export function TodayScreen() {
  const dayKey = useTodayKey()
  return (
    <div>
      <h1>Today</h1>
      <p className="muted">{dayKey}</p>
      <NoteCard />
      <DailyList dayKey={dayKey} />
    </div>
  )
}
