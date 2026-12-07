import { useSyncExternalStore } from 'react'
import { getDailyTasks, subscribeToDailyTasks } from '../../data/repos/dailyTasksRepo'
import { getNotes, subscribeToNotes } from '../../data/repos/notesRepo'

export function useStorageInfo() {
  const tasks = useSyncExternalStore(subscribeToDailyTasks, getDailyTasks)
  const notes = useSyncExternalStore(subscribeToNotes, getNotes)
  return { taskCount: tasks.length, noteCount: notes.size }
}
