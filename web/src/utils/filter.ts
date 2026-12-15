/** A second-order Butterworth section. Coefficients are normalized by a0.
 * Initialize with constant prehistory to avoid an artificial step at the start of a trace. */
function section(rate: number, cutoff: number, highPass: boolean) {
  const w = (2 * Math.PI * cutoff) / rate
  const c = Math.cos(w)
  const alpha = Math.sin(w) / Math.SQRT2
  const sign = highPass ? -1 : 1
  const b0 = (1 - sign * c) / (2 * (1 + alpha))
  const a1 = (-2 * c) / (1 + alpha)
  const a2 = (1 - alpha) / (1 + alpha)
  let x1: number | undefined
  let x2: number
  let y1 = 0
  let y2 = 0

  return (x: number) => {
    if (x1 === undefined) {
      x1 = x2 = x
      if (!highPass) y1 = y2 = x
    }
    const y = b0 * (x + sign * 2 * x1 + x2) - a1 * y1 - a2 * y2
    x2 = x1
    x1 = x
    y2 = y1
    y1 = y
    return y
  }
}

/** Keep one filter per continuous segment, not per packet. For Trace display only. */
export function createBandpassFilter(sampleRate: number, lowCutoff: number, highCutoff: number) {
  if (!(0 < lowCutoff && lowCutoff < highCutoff && highCutoff < sampleRate / 2)) {
    throw new RangeError('Cutoffs must be ordered and below the Nyquist frequency')
  }
  const highPass = section(sampleRate, lowCutoff, true)
  const lowPass = section(sampleRate, highCutoff, false)
  return (samples: number[]) => samples.map((value) => lowPass(highPass(value)))
}
