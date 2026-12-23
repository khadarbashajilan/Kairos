/**
 * Colours shared by everything in the 3D scene.
 * Lighting tints them, so they look different at dawn, midday and dusk.
 */
export const palette = {
  // Land and water
  deepSea: 0x2f7f9e, shallows: 0x58b3bd, sand: 0xf0d6a2, grass: 0x8cc06d, meadow: 0x6aa85f,
  // Trees
  pine: 0x2f7a5c, leaf: 0x5da25a, blossom: 0xf2a3ae, trunk: 0x7d5642,
  // Buildings
  cream: 0xfff1d8, paper: 0xfffdf6, coral: 0xe8604c, brick: 0xb9483f, wood: 0x8a5a3c,
  // Details
  pencil: 0xf6b93b, graphite: 0x3a3a44, rock: 0x8d8ba6, snow: 0xffffff, lamp: 0xffd57a,
} as const;
