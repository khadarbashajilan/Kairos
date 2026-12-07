import { useSyncExternalStore } from 'react'
import { getTasks, subscribeToTasks } from './repos/tasksRepo'
import { getNotes, subscribeToNotes } from './repos/notesRepo'
import { getRoutines, subscribeToRoutines } from './repos/routinesRepo'

export function useTaskSnapshot() {
  return useSyncExternalStore(subscribeToTasks, getTasks)
}

export function useTasksForDay(dayKey: string) {
  return useTaskSnapshot().filter((task) => task.dayKey === dayKey)
}

export function useNotes() {
  return useSyncExternalStore(subscribeToNotes, getNotes)
}

export function useRoutineSnapshot() {
  return useSyncExternalStore(subscribeToRoutines, getRoutines)
}
