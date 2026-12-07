import { useRoutineSnapshot } from '../../data/hooks'
import { getRoutinesForDay, setRoutineDone } from '../../data/repos/routinesRepo'
import { parseDayKey } from '../../shared/dates/dayKey'
import { useToast } from '../../shared/toast/ToastProvider'
import { RoutineOccurrences } from './RoutineOccurrences'

export function TodayRoutines({ dayKey }: { dayKey: string }) {
  const routines = useRoutineSnapshot()
  const occurrences = getRoutinesForDay(routines, dayKey)
  const nextStart = routines
    .filter(({ schedules, endsOn }) => {
      const start = schedules[0].effectiveFrom
      return start > dayKey && (endsOn === null || start < endsOn)
    })
    .map(({ schedules }) => schedules[0].effectiveFrom)
    .sort()[0]
  const { show } = useToast()

  function toggle(id: string, done: boolean) {
    try {
      setRoutineDone(id, dayKey, done)
    } catch (error) {
      show(error instanceof Error ? error.message : 'Could not update this routine.')
    }
  }

  return (
    <section aria-labelledby="today-routines-heading">
      <h2 id="today-routines-heading">Routines</h2>
      {occurrences.length === 0 && nextStart ? (
        <p className="muted">
          No routines today. Your next routine starts{' '}
          {parseDayKey(nextStart).toLocaleDateString()}.
        </p>
      ) : (
        <RoutineOccurrences occurrences={occurrences} onToggle={toggle} />
      )}
    </section>
  )
}
