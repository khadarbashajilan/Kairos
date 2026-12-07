export interface Task {
  id: string
  title: string
  dayKey: string
  status: 'open' | 'done'
  createdAt: string
}
