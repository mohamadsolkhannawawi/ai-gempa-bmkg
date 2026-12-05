import { getAccessToken } from '@src/auth'
import { SOCKET_IO_BASE_URL } from '@src/constants/env'
import { IS_PREVIEW } from '@src/preview/flag'
import { getPreviewSocketFactory } from '@src/preview/registry'
import { io, ManagerOptions, SocketOptions } from 'socket.io-client'

/** Waveform Socket.IO connection; a synthetic stream in UI preview mode. */
export const createWaveformSocket = (options: Partial<ManagerOptions & SocketOptions>) => {
  const previewFactory = IS_PREVIEW ? getPreviewSocketFactory() : null
  // auth as a callback so every reconnect sends the current (refreshed) token
  return previewFactory
    ? previewFactory()
    : io(SOCKET_IO_BASE_URL, { ...options, auth: (cb) => cb({ token: getAccessToken() ?? '' }) })
}
