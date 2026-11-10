/**
 * Asks the browser not to evict this site's data under storage pressure.
 * Browsers may ignore it or prompt the user; either way the app keeps working.
 */
export async function requestPersistence(): Promise<void> {
  try {
    if (navigator.storage?.persist && !(await navigator.storage.persisted())) {
      await navigator.storage.persist()
    }
  } catch {
    // Unsupported or blocked: nothing to do.
  }
}
