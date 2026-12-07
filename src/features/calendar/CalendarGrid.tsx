import { buildMonthGrid, monthLabel, WEEKDAY_LABELS } from '../../shared/dates/calendar'
import { parseDayKey } from '../../shared/dates/dayKey'
import type { DayCounts } from './useMonthCounts'

interface CalendarGridProps {
  year: number
  month: number
  counts: DayCounts
  selectedDay: string
  today: string
  onSelect: (dayKey: string) => void
  onPrevMonth: () => void
  onNextMonth: () => void
  onJumpToToday: () => void
}

export function CalendarGrid({
  year,
  month,
  counts,
  selectedDay,
  today,
  onSelect,
  onPrevMonth,
  onNextMonth,
  onJumpToToday,
}: CalendarGridProps) {
  const weeks = buildMonthGrid(year, month)

  return (
    <div className="calendar">
      <div className="calendar-header">
        <button type="button" onClick={onPrevMonth} aria-label="Previous month">
          ◀
        </button>
        <strong>{monthLabel(year, month)}</strong>
        <button type="button" onClick={onNextMonth} aria-label="Next month">
          ▶
        </button>
        <button type="button" onClick={onJumpToToday}>
          Today
        </button>
      </div>

      <div className="calendar-grid">
        {WEEKDAY_LABELS.map((label) => (
          <div key={label} className="calendar-weekday">
            {label}
          </div>
        ))}

        {weeks.flat().map((dayKey, index) => {
          if (!dayKey) return <div key={`pad-${index}`} />
          const entry = counts[dayKey]
          const total = entry ? entry.open + entry.done : 0
          const classes = [
            'calendar-day',
            dayKey === today ? 'is-today' : '',
            dayKey === selectedDay ? 'is-selected' : '',
          ]
          return (
            <button
              key={dayKey}
              type="button"
              className={classes.filter(Boolean).join(' ')}
              aria-pressed={dayKey === selectedDay}
              aria-label={`${parseDayKey(dayKey).toDateString()}, ${total} planned items`}
              onClick={() => onSelect(dayKey)}
            >
              <span>{parseDayKey(dayKey).getDate()}</span>
              {total > 0 ? <small className="calendar-count">{total}</small> : null}
            </button>
          )
        })}
      </div>
    </div>
  )
}
