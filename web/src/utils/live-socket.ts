/** Each reconnect opens a new authenticated connection. Only one attempt or retry may be pending. */
export function startLiveSocket(
  getUrl: () => Promise<string>,
  onMessage: (data: string) => void,
  onConnecting: (connecting: boolean) => void
) {
  let socket: WebSocket | null = null
  let timer: number | undefined
  let stopped = false
  let attempts = 0

  const release = () => {
    window.clearTimeout(timer)
    if (!socket) return
    socket.onclose = socket.onmessage = socket.onerror = null
    socket.close()
    socket = null
  }

  const retry = () => {
    release()
    if (stopped) return
    onConnecting(true)
    timer = window.setTimeout(connect, Math.min(1000 * 2 ** attempts++, 30_000))
  }

  const connect = async () => {
    if (stopped) return
    try {
      const url = await getUrl()
      if (stopped) return
      socket = new WebSocket(url)
    } catch {
      retry()
      return
    }
    timer = window.setTimeout(retry, 20_000)
    socket.onmessage = (event) => {
      // Receiving the server acknowledgement, not just upgrading, confirms the session.
      window.clearTimeout(timer)
      onConnecting(false)
      attempts = 0
      onMessage(event.data)
    }
    socket.onerror = retry
    socket.onclose = (event) => {
      // Invalid credentials require a new login, not an endless connection loop.
      if (event.code === 4401 || event.code === 4403) release()
      else retry()
    }
  }

  void connect()
  return () => {
    stopped = true
    release()
  }
}
