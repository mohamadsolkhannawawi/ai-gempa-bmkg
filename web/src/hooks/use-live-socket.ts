import { freshToken } from '@src/auth'
import { startLiveSocket } from '@src/utils/live-socket'
import { socketUrl } from '@src/utils/socket-url'
import { onMounted, onUnmounted, ref } from 'vue'

export default function useLiveSocket<T>(path: string, onData: (message: T) => void) {
  const isConnecting = ref(true)
  let stop: (() => void) | undefined
  onMounted(() => {
    stop = startLiveSocket(
      async () => {
        await freshToken()
        return socketUrl(path)
      },
      (raw) => {
        let data
        try {
          data = JSON.parse(raw)
        } catch {
          return
        }
        if (data && typeof data === 'object' && data.status !== 'connected') onData(data)
      },
      (connecting) => {
        isConnecting.value = connecting
      }
    )
  })
  onUnmounted(() => stop?.())
  return { isConnecting }
}
