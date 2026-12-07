import { useSyncExternalStore } from 'react'
import { getDailyTasks, subscribeToDailyTasks } from './repos/dailyTasksRepo'
import { getNoteText, subscribeToNote } from './repos/notesRepo'
import { getRoutines, getRoutinesForDay, subscribeToRoutines } from './repos/routinesRepo'

export function useDailyTaskSnapshot() {
  return useSyncExternalStore(subscribeToDailyTasks, getDailyTasks)
}

export function useTasksForDay(dayKey: string) {
  return useDailyTaskSnapshot().filter((task) => task.dayKey === dayKey)
}

export function useNoteText() {
  return useSyncExternalStore(subscribeToNote, getNoteText)
}

export function useRoutineSnapshot() {
  return useSyncExternalStore(subscribeToRoutines, getRoutines)
}

export function useRoutinesForDay(dayKey: string) {
  return getRoutinesForDay(useRoutineSnapshot(), dayKey)
}
