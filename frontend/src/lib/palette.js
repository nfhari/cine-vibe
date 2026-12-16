/** Aurora poster palette: ocean, teal, cyan, mint, lime, amber, sunset orange. No pink/purple. */
export const PALETTE = [
  ['#00d4ff', '#0a5cff'],
  ['#3dffa2', '#00a3a3'],
  ['#c6ff3d', '#00c98d'],
  ['#ffb020', '#ff6a00'],
  ['#00e0c6', '#1e6bff'],
  ['#ffd23f', '#3dffa2'],
  ['#ff7a3d', '#ffc93d'],
  ['#22e1ff', '#3dffa2'],
]

/** Stable colour pair for a title, independent of what the DB stores. */
export const accentFor = (title) => PALETTE[(Number(title?.id) || title?.name?.length || 0) % PALETTE.length]
