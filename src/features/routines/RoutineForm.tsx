import { useState, type FormEvent } from 'react'
import {
  createRoutine,
  endRoutine,
  getRoutineSchedule,
  updateRoutineSchedule,
  type Routine,
} from '../../data/repos/routinesRepo'

export type RoutineFormAction =
  { kind: 'create' } | { kind: 'edit' | 'end'; routine: Routine }

interface RoutineFormProps {
  action: RoutineFormAction
  today: string
  onClose: () => void
}

export function RoutineForm({ action, today, onClose }: RoutineFormProps) {
  const [error, setError] = useState('')
  const routine = action.kind === 'create' ? undefined : action.routine
  const start = routine?.schedules[0].effectiveFrom ?? today
  const firstDate = start > today ? start : today
  const schedule = routine && getRoutineSchedule(routine, firstDate)
  const ending = action.kind === 'end'
  const heading = ending
    ? 'End routine'
    : action.kind === 'edit'
      ? 'Edit routine'
      : 'New routine'

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const effectiveFrom = String(data.get('date') ?? '')

    try {
      if (action.kind === 'end') {
        endRoutine(action.routine.id, effectiveFrom)
      } else {
        const next = {
          effectiveFrom,
          title: String(data.get('title') ?? ''),
          startTime: String(data.get('startTime') ?? ''),
          endTime: String(data.get('endTime') ?? ''),
        }
        if (action.kind === 'create') createRoutine(next)
        else updateRoutineSchedule(action.routine.id, next)
      }
      onClose()
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Could not save this routine.')
    }
  }

  return (
    <section aria-labelledby="routine-form-heading">
      <h2 id="routine-form-heading">{heading}</h2>
      <form className="routine-form" onSubmit={submit}>
        {!ending && (
          <>
            <label>
              Title
              <input name="title" defaultValue={schedule?.title} required />
            </label>
            <div className="routine-times">
              <label>
                Start time
                <input
                  name="startTime"
                  type="time"
                  defaultValue={schedule?.startTime}
                  required
                />
              </label>
              <label>
                End time
                <input
                  name="endTime"
                  type="time"
                  defaultValue={schedule?.endTime}
                  required
                />
              </label>
            </div>
          </>
        )}
        <label>
          {ending ? 'Ends on' : 'Starts on'}
          <input
            name="date"
            type="date"
            defaultValue={firstDate}
            min={ending ? firstDate : today}
            required
          />
        </label>
        {ending && <p className="muted">The routine stops appearing on this date.</p>}
        {error && <p role="alert">{error}</p>}
        <div className="row">
          <button type="submit">{ending ? 'Confirm end date' : 'Save routine'}</button>
          <button type="button" onClick={onClose}>
            Cancel
          </button>
        </div>
      </form>
    </section>
  )
}
