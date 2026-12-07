import { dayKeyOf } from './dayKey'

/** Weeks start on Monday. `month` is 0-based, like Date. */
export const WEEKDAY_LABELS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

/** First and last day keys of a month. */
export function monthRange(year: number, month: number): [string, string] {
  return [dayKeyOf(new Date(year, month, 1)), dayKeyOf(new Date(year, month + 1, 0))]
}

/** Weeks of day keys; `null` pads the days outside the month. */
export function buildMonthGrid(year: number, month: number): Array<Array<string | null>> {
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  const leading = (new Date(year, month, 1).getDay() + 6) % 7

  const cells: Array<string | null> = [
    ...Array<null>(leading).fill(null),
    ...Array.from({ length: daysInMonth }, (_, i) =>
      dayKeyOf(new Date(year, month, i + 1)),
    ),
  ]
  while (cells.length % 7 !== 0) cells.push(null)

  const weeks: Array<Array<string | null>> = []
  for (let i = 0; i < cells.length; i += 7) weeks.push(cells.slice(i, i + 7))
  return weeks
}

export function monthLabel(year: number, month: number): string {
  return new Date(year, month, 1).toLocaleDateString(undefined, {
    month: 'long',
    year: 'numeric',
  })
}
