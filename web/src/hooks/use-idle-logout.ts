import { logout } from '@src/auth'
import { IDLE_LOGOUT_MIN } from '@src/constants/env'
import { onMounted, onUnmounted } from 'vue'
import { toast } from 'vue3-toastify'

const EVENTS = ['mousemove', 'keydown', 'click', 'touchstart', 'scroll', 'wheel'] as const
const SHARED_KEY = 'seisra-last-activity' // shared by every tab: activity in one keeps all signed in
const WARN_TOAST = 'idle-logout-warning'
/** Set before the reload that follows logout, read by the login page to show the reason. */
export const IDLE_FLAG = 'seisra-idle-logout'

const readShared = () => {
  try {
    return Number(localStorage.getItem(SHARED_KEY)) || 0
  } catch {
    return 0
  }
}
const writeShared = (at: number) => {
  try {
    localStorage.setItem(SHARED_KEY, String(at))
  } catch {
    // storage unavailable: this tab keeps its own clock
  }
}

/** Sign the user out after VITE_IDLE_LOGOUT_MIN minutes without input, warning 1 minute before. */
export default function useIdleLogout() {
  const limit = IDLE_LOGOUT_MIN * 60_000
  if (limit <= 0) return

  let last = Date.now()
  let warned = false
  let timer: ReturnType<typeof setInterval> | undefined
  // Reopening the browser later must not resume an idle session: the stored token lives 24 h.
  const previous = readShared()
  if (previous && last - previous >= limit) last = previous
  else writeShared(last)

  const clearWarning = () => {
    warned = false
    toast.remove(WARN_TOAST)
  }

  const onActivity = () => {
    const now = Date.now()
    if (now - last < 5_000 && !warned) return // throttle: mousemove fires constantly
    last = now
    writeShared(now)
    if (warned) clearWarning()
  }

  const check = () => {
    // Wall-clock difference, so a sleeping laptop or a throttled background tab still counts.
    const idle = Date.now() - Math.max(last, readShared())
    if (warned && idle < limit - 60_000) clearWarning() // another tab saw activity
    if (idle >= limit) {
      clearInterval(timer)
      try {
        sessionStorage.setItem(IDLE_FLAG, '1')
      } catch {
        // the toast after reload is lost, the logout still happens
      }
      toast.info('Sesi berakhir karena tidak ada aktivitas')
      void logout()
    } else if (idle >= limit - 60_000 && !warned) {
      warned = true
      toast.warning('Sesi akan berakhir dalam 1 menit karena tidak ada aktivitas', {
        toastId: WARN_TOAST,
        autoClose: false
      })
    }
  }

  onMounted(() => {
    EVENTS.forEach((e) => window.addEventListener(e, onActivity, { passive: true, capture: true }))
    timer = setInterval(check, 5_000)
  })
  onUnmounted(() => {
    EVENTS.forEach((e) => window.removeEventListener(e, onActivity, { capture: true }))
    clearInterval(timer)
  })
}
