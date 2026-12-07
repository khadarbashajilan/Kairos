import { useTodayKey } from '../../shared/clock/useTodayKey'
import { DailyList } from './DailyList'

export function TodayScreen() {
  const dayKey = useTodayKey()
  return (
    <div>
      <p className="muted">{dayKey}</p>
      <DailyList dayKey={dayKey} />
    </div>
  )
}
