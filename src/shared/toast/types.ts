import type { ReactNode } from 'react'

export type UndoAction = () => Promise<void> | void

export interface ToastApi {
  show: (message: string, undo?: UndoAction) => void
}

export interface ToastState {
  id: number
  message: string
  undo?: UndoAction
}

export interface ToastProviderProps {
  children: ReactNode
}

export interface ToastProps {
  toast: ToastState
  onDismiss: () => void
}
