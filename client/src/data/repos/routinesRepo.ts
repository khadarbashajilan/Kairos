import { dayKeyOf, parseDayKey } from '../../shared/dates/dayKey'
import { createMemoryStore } from '../createMemoryStore'

export interface RoutineSchedule {
  effectiveFrom: string
  title: string
  startTime: string
  endTime: string
}

export interface Routine {
  id: string
  // The first schedule is the start of the routine. Later entries take effect in date order.
  schedules: readonly RoutineSchedule[]
  // The routine stops occurring on this date.
  endsOn: string | null
  completedDays: readonly string[]
}

export interface RoutineOccurrence {
  routineId: string
  title: string
  startTime: string
  endTime: string
  done: boolean
}

const {
  getSnapshot: getRoutines,
  subscribe: subscribeToRoutines,
  setSnapshot: setRoutines,
} = createMemoryStore<readonly Routine[]>([])

export { getRoutines, subscribeToRoutines }

export function getRoutineSchedule(routine: Routine, dayKey: string) {
  let schedule: RoutineSchedule | undefined
  for (const candidate of routine.schedules) {
    if (candidate.effectiveFrom > dayKey) break
    schedule = candidate
  }
  return schedule
}

export function getRoutinesForDay(routines: readonly Routine[], dayKey: string) {
  const occurrences: RoutineOccurrence[] = []
  for (const routine of routines) {
    if (routine.endsOn !== null && dayKey >= routine.endsOn) continue
    const schedule = getRoutineSchedule(routine, dayKey)
    if (!schedule) continue
    occurrences.push({
      routineId: routine.id,
      title: schedule.title,
      startTime: schedule.startTime,
      endTime: schedule.endTime,
      done: routine.completedDays.includes(dayKey),
    })
  }
  return occurrences.sort(
    (a, b) => a.startTime.localeCompare(b.startTime) || a.title.localeCompare(b.title),
  )
}

function validateDate(dayKey: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dayKey) || dayKeyOf(parseDayKey(dayKey)) !== dayKey) {
    throw new Error('Enter a valid date.')
  }
  if (dayKey < dayKeyOf(new Date())) throw new Error('Choose today or a future date.')
}

function validateSchedule(schedule: RoutineSchedule): RoutineSchedule {
  validateDate(schedule.effectiveFrom)
  const title = schedule.title.trim()
  if (!title) throw new Error('Enter a routine title.')
  const validTime = /^([01]\d|2[0-3]):[0-5]\d$/
  if (!validTime.test(schedule.startTime) || !validTime.test(schedule.endTime)) {
    throw new Error('Enter valid start and end times.')
  }
  if (schedule.endTime <= schedule.startTime) {
    throw new Error('End time must be later than start time on the same day.')
  }
  return { ...schedule, title }
}

function updateRoutine(id: string, change: (routine: Routine) => Routine) {
  const routines = getRoutines()
  const routine = routines.find((entry) => entry.id === id)
  if (!routine) throw new Error('This routine is unavailable.')
  const updated = change(routine)
  setRoutines(routines.map((entry) => (entry.id === id ? updated : entry)))
}

export function createRoutine(schedule: RoutineSchedule) {
  const initial = validateSchedule(schedule)
  setRoutines([
    ...getRoutines(),
    { id: crypto.randomUUID(), schedules: [initial], endsOn: null, completedDays: [] },
  ])
}

export function updateRoutineSchedule(id: string, schedule: RoutineSchedule) {
  const next = validateSchedule(schedule)
  updateRoutine(id, (routine) => {
    const effectiveFrom = next.effectiveFrom
    if (routine.endsOn !== null && effectiveFrom >= routine.endsOn) {
      throw new Error('Choose a start date before this routine ends.')
    }
    // Moving a future routine earlier replaces its original start.
    const startsOn = routine.schedules[0].effectiveFrom
    const dateToReplace = effectiveFrom < startsOn ? startsOn : effectiveFrom
    const schedules = routine.schedules.filter(
      (entry) => entry.effectiveFrom !== dateToReplace,
    )
    schedules.push(next)
    schedules.sort((a, b) => a.effectiveFrom.localeCompare(b.effectiveFrom))
    return { ...routine, schedules }
  })
}

export function endRoutine(id: string, date: string) {
  validateDate(date)
  updateRoutine(id, (routine) => {
    if (!getRoutineSchedule(routine, date))
      throw new Error('Choose the start date or later.')
    if (routine.endsOn !== null) throw new Error('This routine already has an end date.')
    return { ...routine, endsOn: date }
  })
}

export function deleteRoutine(id: string) {
  const routines = getRoutines()
  const index = routines.findIndex((routine) => routine.id === id)
  const deleted = routines[index]
  if (!deleted) throw new Error('This routine is unavailable.')
  setRoutines(routines.filter((routine) => routine.id !== id))

  return () => {
    const current = [...getRoutines()]
    current.splice(index, 0, deleted)
    setRoutines(current)
  }
}

export function setRoutineDone(id: string, dayKey: string, done: boolean) {
  if (dayKey !== dayKeyOf(new Date()))
    throw new Error('You can only update today’s routines.')
  updateRoutine(id, (routine) => {
    if (
      !getRoutineSchedule(routine, dayKey) ||
      (routine.endsOn !== null && dayKey >= routine.endsOn)
    ) {
      throw new Error('This routine is not scheduled for today.')
    }
    const completedDays = routine.completedDays.filter((date) => date !== dayKey)
    if (done) completedDays.push(dayKey)
    return { ...routine, completedDays }
  })
}
