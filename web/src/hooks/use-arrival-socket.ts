import { WebsocketArrivalResponse } from '@src/types/waveform'

import useLiveSocket from './use-live-socket'

export default function useArrivalSocket() {
  return useLiveSocket<WebsocketArrivalResponse>('/wsarrivalpick', (msg) => {
    const { network, station, picks, pick_source_id } = msg
    if (!network || !station || !pick_source_id || !Array.isArray(picks) || !picks.length) return
    window.socketData ??= {}
    const key = `${network}.${station}`
    const data = (window.socketData[key] ??= { picks: {}, arrivals: {} })
    delete data.picks[pick_source_id]
    const arrivals = (data.arrivals[pick_source_id] ??= [])
    for (const pick of picks) {
      if (!arrivals.some((item) => item._id === pick._id)) {
        arrivals.push({ _id: pick._id, pick_source_id, station, timestamp: pick.timestamp, phase_type: pick.type })
      }
    }
  })
}
