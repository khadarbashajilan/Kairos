import type { ToastProps } from './types'

export function Toast({ toast, onDismiss }: ToastProps) {
  return (
    <div className="toast" role="status">
      <span>{toast.message}</span>
      {toast.undo ? (
        <button
          type="button"
          onClick={() => {
            void toast.undo?.()
            onDismiss()
          }}
        >
          Undo
        </button>
      ) : null}
      <button type="button" aria-label="Dismiss" onClick={onDismiss}>
        ×
      </button>
    </div>
  )
}
