import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from './app/App'
import { requestPersistence } from './shared/storage/requestPersistence'
import { ToastProvider } from './shared/toast/ToastProvider'
import './index.css'

void requestPersistence()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ToastProvider>
      <App />
    </ToastProvider>
  </StrictMode>,
)
