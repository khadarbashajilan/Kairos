import Dexie, { type Table } from 'dexie'
import type { DailyTask, Note } from './types'

class TaskDb extends Dexie {
  dailyTasks!: Table<DailyTask, string>
  notes!: Table<Note, string>

  constructor() {
    super('kairos')
    this.version(1).stores({
      timelineTasks: 'id, [status+dueAt]',
      dailyTasks: 'id, [dayKey+status], status',
      meta: 'key',
    })
    // Drop tables from v1 that the app no longer uses.
    this.version(2).stores({
      timelineTasks: null,
      dailyTasks: 'id, [dayKey+status]',
      meta: null,
    })
    this.version(3).stores({
      notes: 'id',
    })
  }
}

export const db = new TaskDb()
