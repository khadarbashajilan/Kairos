import { db } from '../db'
import type { Note } from '../types'

export function getNote(id: string): Promise<Note | undefined> {
  return db.notes.get(id)
}

/** Saves the note. Empty text removes it. */
export async function saveNote(id: string, text: string): Promise<void> {
  const value = text.trim()
  if (!value) {
    await db.notes.delete(id)
    return
  }
  await db.notes.put({ id, text: value, updatedAt: new Date().toISOString() })
}

export function countNotes(): Promise<number> {
  return db.notes.count()
}
