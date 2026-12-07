import type { RoutineOccurrence } from '../../data/repos/routinesRepo'

interface RoutineOccurrencesProps {
  occurrences: RoutineOccurrence[]
  onToggle?: (id: string, done: boolean) => void
}

export function RoutineOccurrences({ occurrences, onToggle }: RoutineOccurrencesProps) {
  if (occurrences.length === 0) return <p className="muted">No routines scheduled.</p>

  return (
    <ul className="list">
      {occurrences.map((occurrence) => (
        <li key={occurrence.routineId} className={occurrence.done ? 'done' : undefined}>
          <label>
            <input
              type="checkbox"
              checked={occurrence.done}
              disabled={onToggle === undefined}
              onChange={(event) => onToggle?.(occurrence.routineId, event.target.checked)}
            />
            <span>
              <time dateTime={occurrence.startTime}>{occurrence.startTime}</time>
              {'–'}
              <time dateTime={occurrence.endTime}>{occurrence.endTime}</time>{' '}
              {occurrence.title}
            </span>
          </label>
        </li>
      ))}
    </ul>
  )
}
