import { SOCKET_BASE_URL } from '@src/constants/env'
import Cookies from 'js-cookie'

/** WebSocket URL with the login token: ws-general closes sockets without one (code 4401). */
export const socketUrl = (path: string) => {
  const token = Cookies.get('access_token') ?? ''
  return `${SOCKET_BASE_URL}${path}?token=${encodeURIComponent(token)}`
}
