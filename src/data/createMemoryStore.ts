export function createMemoryStore<T>(initialSnapshot: T) {
  let snapshot = initialSnapshot
  const listeners = new Set<() => void>()

  return {
    getSnapshot: () => snapshot,
    subscribe(listener: () => void) {
      listeners.add(listener)
      return () => {
        listeners.delete(listener)
      }
    },
    setSnapshot(next: T) {
      snapshot = next
      listeners.forEach((listener) => listener())
    },
  }
}
