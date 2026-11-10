import { useState } from 'react'
import { useNote } from './useNote'

const MAX_LENGTH = 2000

export function NoteCard() {
  const { text, save } = useNote()
  const [draft, setDraft] = useState<string | null>(null)

  if (text === undefined) return null

  const isEditing = draft !== null

  const handleSave = async () => {
    if (draft !== null && (await save(draft))) setDraft(null)
  }

  return (
    <section className="note">
      <div className="note-header">
        <h2>Note</h2>
        {!isEditing && (
          <button type="button" onClick={() => setDraft(text)}>
            {text ? 'Edit' : 'Add'}
          </button>
        )}
      </div>

      {isEditing ? (
        <>
          <textarea
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            maxLength={MAX_LENGTH}
            rows={5}
            aria-label="Note"
            autoFocus
          />
          <div className="row">
            <button type="button" onClick={() => void handleSave()}>
              Save
            </button>
            <button type="button" onClick={() => setDraft(null)}>
              Cancel
            </button>
          </div>
        </>
      ) : text ? (
        <p className="note-text">{text}</p>
      ) : (
        <p className="muted">No note yet.</p>
      )}
    </section>
  )
}
