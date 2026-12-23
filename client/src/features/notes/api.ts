/** Notes requests. Every response is checked before the rest of the app uses it. */
import { isObject, request } from "../../shared/api/http";

/** A note as it appears on the board. `preview` is the start of its text. */
export type NoteSummary = { id: string; title: string; preview: string };
/** The parts of a note that can be edited. */
export type Draft = { title: string; text: string };
export type Note = { id: string } & Draft;

/** Notes shown on one page of the board. */
export const pageSize = 50;
/** Characters of text in a preview, as sent by the server. */
const previewLength = 240;

const notePath = (id: string) => `/notes/${encodeURIComponent(id)}`;

/** Check a board entry. Throws if the response has another shape. Servers without previews still work. */
function parseSummary(value: unknown): NoteSummary {
  if (isObject(value) && typeof value.id === "string" && typeof value.title === "string") {
    return { id: value.id, title: value.title, preview: typeof value.preview === "string" ? value.preview : "" };
  }
  throw new Error("Invalid notes list");
}

/** Turn a full note into its board entry, for showing a change before the board reloads. */
export function summarize({ id, title, text }: Note): NoteSummary {
  return { id, title, preview: text.slice(0, previewLength) };
}

/** Check a full note. Throws if the response has another shape. */
function parseNote(value: unknown): Note {
  if (isObject(value) && typeof value.id === "string" && typeof value.title === "string"
    && typeof value.text === "string") {
    return { id: value.id, title: value.title, text: value.text };
  }
  throw new Error("Invalid note response");
}

/**
 * List a page of notes, oldest first.
 * Asks for one more than a page holds, so a longer result means there is a next page.
 */
export async function listNotes(page: number, signal: AbortSignal): Promise<NoteSummary[]> {
  const data = await request(`/notes?limit=${pageSize + 1}&offset=${page * pageSize}`, { signal });
  if (Array.isArray(data)) return data.map(parseSummary);
  throw new Error("Invalid notes list");
}

/** Read one note. */
export async function openNote(id: string, signal: AbortSignal) {
  return parseNote(await request(notePath(id), { signal }));
}

/** Create a note, or replace the one with the given ID. Returns it as saved, with whitespace trimmed. */
export async function saveNote(id: string | undefined, { title, text }: Draft) {
  const body = JSON.stringify({ title, text });
  return parseNote(id
    ? await request(notePath(id), { method: "PUT", body })
    : await request("/notes", { method: "POST", body }));
}

/** Permanently delete a note. */
export async function deleteNote(id: string) {
  await request(notePath(id), { method: "DELETE" });
}
