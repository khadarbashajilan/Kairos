import { useState } from 'react'
import { CalendarGrid } from '../features/calendar/CalendarGrid'
import { DayTasks } from '../features/calendar/DayTasks'
import { useMonthCounts } from '../features/calendar/useMonthCounts'
import { useTodayKey } from '../shared/clock/useTodayKey'
import { parseDayKey } from '../shared/dates/dayKey'

export function CalendarScreen() {
  const today = useTodayKey()
  const [selectedDay, setSelectedDay] = useState(today)
  const [{ year, month }, setView] = useState(() => {
    const date = parseDayKey(today)
    return { year: date.getFullYear(), month: date.getMonth() }
  })
  const counts = useMonthCounts(year, month)

  // Date(year, month ± 1) normalises month overflow across year boundaries.
  const shiftMonth = (delta: number) => {
    const date = new Date(year, month + delta, 1)
    setView({ year: date.getFullYear(), month: date.getMonth() })
  }

  const jumpToToday = () => {
    const date = parseDayKey(today)
    setView({ year: date.getFullYear(), month: date.getMonth() })
    setSelectedDay(today)
  }

  return (
    <div className="calendar-screen">
      <h1>Calendar</h1>
      <CalendarGrid
        year={year}
        month={month}
        counts={counts}
        selectedDay={selectedDay}
        today={today}
        onSelect={setSelectedDay}
        onPrevMonth={() => shiftMonth(-1)}
        onNextMonth={() => shiftMonth(1)}
        onJumpToToday={jumpToToday}
      />
      <DayTasks dayKey={selectedDay} />
    </div>
  )
}
