import api from '@src/utils/api'
import axios from 'axios'
import Cookies from 'js-cookie'
import type { Socket } from 'socket.io-client'

import { patchWebSocket, PreviewSocketIO } from './fake-sockets'
import { previewAdapter } from './mock-adapter'
import { setPreviewSocketFactory } from './registry'

export const installPreview = () => {
  // Every HTTP request (shared `api` instance and bare `axios` calls) is answered locally.
  axios.defaults.adapter = previewAdapter
  api.defaults.adapter = previewAdapter

  // initAuth reads /auth/config with a bare fetch: answer it here (local login, sign-up open,
  // SSO next to the form; ?sso=0 hides the SSO button, remembered per tab).
  const ssoKnob = new URLSearchParams(location.search).get('sso')
  if (ssoKnob !== null) sessionStorage.setItem('preview-sso', ssoKnob)
  const sso =
    sessionStorage.getItem('preview-sso') === '0'
      ? undefined
      : { issuer: 'https://sso.example.org/realms/multihazard', client_id: 'seisra-web' }
  const realFetch = window.fetch.bind(window)
  window.fetch = (input, init) =>
    String(input instanceof Request ? input.url : input).endsWith('/auth/config')
      ? Promise.resolve(
          new Response(
            JSON.stringify({
              status: true,
              message: 'ok (preview)',
              data: { provider: 'local', allow_signup: true, sso }
            }),
            { headers: { 'Content-Type': 'application/json' } }
          )
        )
      : realFetch(input, init)

  patchWebSocket()
  setPreviewSocketFactory(() => new PreviewSocketIO() as unknown as Socket)

  // Signed in automatically once per tab; "Logout" then shows the real login page,
  // and any username/password signs back in.
  if (!sessionStorage.getItem('preview-booted')) {
    sessionStorage.setItem('preview-booted', '1')
    Cookies.set('access_token', 'preview-token', { expires: 1 })
  }

  console.info(
    '%cUI preview mode%c fixture data only — no requests reach the backend.',
    'background:#2563eb;color:#fff;padding:2px 6px;border-radius:4px',
    ''
  )
}
