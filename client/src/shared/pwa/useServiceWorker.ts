import { useRegisterSW } from 'virtual:pwa-register/react'

/** Registers the service worker and exposes its update / offline-ready state. */
export function useServiceWorker() {
  const {
    offlineReady: [offlineReady, setOfflineReady],
    needRefresh: [needRefresh, setNeedRefresh],
    updateServiceWorker,
  } = useRegisterSW()

  return {
    offlineReady,
    needRefresh,
    applyUpdate: () => updateServiceWorker(true),
    dismiss: () => {
      setOfflineReady(false)
      setNeedRefresh(false)
    },
  }
}
