/** Canvas colour tokens defined in style.css for the active theme. */
export type ThemeColorToken =
  | '--wave-stroke'
  | '--wave-grid'
  | '--wave-label'
  | '--wave-tag-bg'
  | '--wave-z'
  | '--wave-n'
  | '--wave-e'
  | '--pick-p'
  | '--pick-s'
  | '--pick-generic'
  | '--pick-origin'
  | '--pick-cursor'

/** Read a canvas colour token defined in style.css for the active theme. */
export const themeColor = (name: ThemeColorToken, fallback: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback

export type ChannelComponent = 'Z' | 'N' | 'E'

/**
 * The orientation of a SEED channel code (last letter): Z vertical, N/1 north, E/2 east.
 * Accepts a bare channel (`HHZ`) or a full stream id (`IA.KIM08..HHZ`).
 */
export const channelComponent = (channel: string): ChannelComponent | undefined => {
  const code = channel.trim().slice(-1).toUpperCase()
  if (code === 'Z') return 'Z'
  if (code === 'N' || code === '1') return 'N'
  if (code === 'E' || code === '2') return 'E'
  return undefined
}

/** Token for a channel's trace colour: one fixed hue per component, the same on every page. */
export const channelColorToken = (channel: string): ThemeColorToken => {
  const component = channelComponent(channel)
  return component ? (`--wave-${component.toLowerCase()}` as ThemeColorToken) : '--wave-stroke'
}

export const channelColor = (channel: string) => themeColor(channelColorToken(channel), 'teal')

/** Token for a phase marker: P red, S blue, origin time neutral. */
export const phaseColorToken = (phase: string): ThemeColorToken =>
  phase === 'OT' ? '--pick-origin' : phase === 'S' ? '--pick-s' : '--pick-p'
