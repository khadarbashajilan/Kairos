/** Repeatable randomness for scattering scenery. */
/**
 * Create a generator of numbers from 0 up to 1 (the mulberry32 algorithm).
 * The same seed always gives the same numbers, so the world looks alike on every visit.
 */
export function createRandom(seed: number) {
  let state = seed;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let value = Math.imul(state ^ (state >>> 15), 1 | state);
    value = (value + Math.imul(value ^ (value >>> 7), 61 | value)) ^ value;
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}
