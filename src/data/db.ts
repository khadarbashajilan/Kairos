import Dexie, { type Table } from 'dexie'
import type { DailyTask, MetaEntry, TimelineTask } from './types'

class TaskDb extends Dexie {
  timelineTasks!: Table<TimelineTask, string>
  dailyTasks!: Table<DailyTask, string>
  meta!: Table<MetaEntry, string>

  constructor() {
    super('kairos')
    this.version(1).stores({
      timelineTasks: 'id, [status+dueAt]',
      dailyTasks: 'id, [dayKey+status], status',
      meta: 'key',
    })
  }
}

export const db = new TaskDb()
