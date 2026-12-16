import { WSEvent } from '@src/types/ws-event'

import useLiveSocket from './use-live-socket'

export default function useEventSocket(messageHandler: (data: WSEvent) => void) {
  return useLiveSocket<WSEvent & { _id?: string }>('/wsevent', (event) => {
    if (Number.isFinite(event.longitude) && Number.isFinite(event.latitude)) {
      messageHandler({ ...event, id: event.id ?? event._id })
    }
  })
}
