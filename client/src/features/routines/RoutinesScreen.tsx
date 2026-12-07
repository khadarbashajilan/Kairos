import { useState } from 'react'
import { useRoutineSnapshot } from '../../data/hooks'
import {
  deleteRoutine,
  getRoutineSchedule,
  type Routine,
} from '../../data/repos/routinesRepo'
import { useTodayKey } from '../../shared/clock/useTodayKey'
import { useToast } from '../../shared/toast/ToastProvider'
import { RoutineForm, type RoutineFormAction } from './RoutineForm'

function getScheduleForList(routine: Routine, today: string) {
  const firstSchedule = routine.schedules[0]
  const { endsOn } = routine
  if (endsOn !== null && endsOn <= today) {
    const lastActiveSchedule = routine.schedules
      .filter(({ effectiveFrom }) => effectiveFrom < endsOn)
      .at(-1)
    return lastActiveSchedule ?? firstSchedule
  }

  return getRoutineSchedule(routine, today) ?? firstSchedule
}

export function RoutinesScreen() {
  const today = useTodayKey()
  const routines = useRoutineSnapshot()
  const { show } = useToast()
  const [action, setAction] = useState<RoutineFormAction | null>(null)

  function remove(id: string) {
    const undo = deleteRoutine(id)
    if (action && action.kind !== 'create' && action.routine.id === id) setAction(null)
    show('Routine and its history deleted', undo)
  }

  return (
    <div>
      <h1>Routines</h1>
      <div className="row">
        <button type="button" onClick={() => setAction({ kind: 'create' })}>
          Add routine
        </button>
      </div>
      {action && (
        <RoutineForm
          key={action.kind === 'create' ? 'create' : action.kind + action.routine.id}
          action={action}
          today={today}
          onClose={() => setAction(null)}
        />
      )}
      {routines.length === 0 ? (
        <p className="muted">No routines yet.</p>
      ) : (
        <ul className="list routine-list">
          {routines.map((routine) => {
            const startsOn = routine.schedules[0].effectiveFrom
            const { endsOn } = routine
            const hasEnded = endsOn !== null && endsOn <= today
            const schedule = getScheduleForList(routine, today)
            return (
              <li key={routine.id}>
                <div>
                  <p>
                    <strong>{schedule.title}</strong>
                  </p>
                  <p className="muted">
                    Every day ·{' '}
                    <time dateTime={schedule.startTime}>{schedule.startTime}</time>
                    {'–'}
                    <time dateTime={schedule.endTime}>{schedule.endTime}</time>
                    {startsOn > today && ` · Starts ${startsOn}`}
                    {endsOn && ` · ${hasEnded ? 'Ended' : 'Ends'} ${endsOn}`}
                  </p>
                </div>
                <div className="row">
                  {!hasEnded && (
                    <button
                      type="button"
                      aria-label={`Edit ${schedule.title}`}
                      onClick={() => setAction({ kind: 'edit', routine })}
                    >
                      Edit
                    </button>
                  )}
                  {endsOn === null && (
                    <button
                      type="button"
                      aria-label={`End ${schedule.title}`}
                      onClick={() => setAction({ kind: 'end', routine })}
                    >
                      End
                    </button>
                  )}
                  <button
                    type="button"
                    aria-label={`Delete ${schedule.title}`}
                    onClick={() => remove(routine.id)}
                  >
                    Delete
                  </button>
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
