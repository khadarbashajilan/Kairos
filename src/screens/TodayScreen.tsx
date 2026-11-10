import { DailyList } from '../features/daily/DailyList'
import { useTodayKey } from '../shared/clock/useTodayKey'

export function TodayScreen() {
  const dayKey = useTodayKey()
  return (
    <div>
      <h1>Today</h1>
      <p className="muted">{dayKey}</p>
      <DailyList dayKey={dayKey} />
    </div>
  )
}
