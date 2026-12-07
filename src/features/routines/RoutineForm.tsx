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
  const startsOn = routine?.schedules[0].effectiveFrom ?? today
  const defaultDate = startsOn > today ? startsOn : today
  const isEndingRoutine = action.kind === 'end'
  const earliestDate = isEndingRoutine ? defaultDate : today
  const schedule = routine && getRoutineSchedule(routine, defaultDate)
  const heading = isEndingRoutine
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
        {!isEndingRoutine && (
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
          {isEndingRoutine ? 'Ends on' : 'Starts on'}
          <input
            name="date"
            type="date"
            defaultValue={defaultDate}
            min={earliestDate}
            required
          />
        </label>
        {isEndingRoutine && (
          <p className="muted">The routine stops appearing on this date.</p>
        )}
        {error && <p role="alert">{error}</p>}
        <div className="row">
          <button type="submit">
            {isEndingRoutine ? 'Confirm end date' : 'Save routine'}
          </button>
          <button type="button" onClick={onClose}>
            Cancel
          </button>
        </div>
      </form>
    </section>
  )
}
