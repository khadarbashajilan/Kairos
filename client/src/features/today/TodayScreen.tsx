import { useTodayKey } from '../../shared/clock/useTodayKey'
import { TaskList } from '../tasks/TaskList'

export function TodayScreen() {
  const today = useTodayKey()
  return (
    <div>
      <h1>Today</h1>
      <p className="muted">{today}</p>
      <TaskList dayKey={today} today={today} />
    </div>
  )
}
