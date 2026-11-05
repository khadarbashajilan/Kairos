export type TaskStatus = 'open' | 'done'

export interface TimelineTask {
  id: string
  title: string
  notes: string
  dueAt: string
  status: TaskStatus
  completedAt: string | null
  createdAt: string
  updatedAt: string
}

export interface DailyTask {
  id: string
  title: string
  dayKey: string
  status: TaskStatus
  completedAt: string | null
  createdAt: string
  updatedAt: string
}

export interface MetaEntry {
  key: string
  value: unknown
}
