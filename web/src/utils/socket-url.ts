import { SOCKET_BASE_URL } from '@src/constants/env'

import { getAccessToken } from '../auth'

/** WebSocket URL with the login token: ws-general closes sockets without one (code 4401). */
export const socketUrl = (path: string) => {
  const token = getAccessToken() ?? ''
  return `${SOCKET_BASE_URL}${path}?token=${encodeURIComponent(token)}`
}
