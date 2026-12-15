import { WebsocketPickingResponse } from '@src/types/waveform'

import useLiveSocket from './use-live-socket'

export default function usePickingSocket(onPick?: (pick: WebsocketPickingResponse) => void) {
  return useLiveSocket<WebsocketPickingResponse>('/wspicking', (msg) => {
    const { network, station, picks } = msg
    if (!network || !station || !Array.isArray(picks) || !picks.length) return
    window.socketData ??= {}
    const key = `${network}.${station}`
    const data = (window.socketData[key] ??= { picks: {}, arrivals: {} })
    for (const pick of picks) {
      if (!data.arrivals[pick._id]) data.picks[pick._id] = { _id: pick._id, timestamp: pick.timestamp }
    }
    onPick?.(msg)
  })
}
