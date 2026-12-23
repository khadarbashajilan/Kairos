/** Picks the paper colour of a sticky note. */

const tones = ["periwinkle", "lilac", "sky"] as const;

/** Choose a colour from the note's ID, so a note keeps its colour on the board, when open and after a reload. */
export function stickyTone(id: string) {
  let sum = 0;
  for (const character of id) sum += character.charCodeAt(0);
  return tones[sum % tones.length];
}
