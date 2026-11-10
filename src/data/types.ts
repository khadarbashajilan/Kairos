export type TaskStatus = 'open' | 'done'

export interface DailyTask {
  id: string
  title: string
  dayKey: string
  status: TaskStatus
  completedAt: string | null
  createdAt: string
  updatedAt: string
}

export interface Note {
  id: string
  text: string
  updatedAt: string
}
