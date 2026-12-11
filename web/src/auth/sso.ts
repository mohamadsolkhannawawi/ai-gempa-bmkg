/**
 * SSO next to password login (PRD D14, local mode with `sso` in /auth/config).
 *
 * "Masuk dengan SSO" sends the user to Keycloak (Authorization Code + PKCE S256). On the way
 * back, before the app mounts, the Keycloak access token is exchanged once at
 * /auth/sso/exchange for the app's own token, and the Keycloak tokens are dropped: from then on
 * the session is a normal local one. Keycloak only proves identity; the account, role and
 * organization are Seisra's own (the username must match).
 */
import { IS_PREVIEW } from '@src/preview/flag'
import { LoginResponse } from '@src/types/auth'
import api from '@src/utils/api'
import { AxiosError } from 'axios'
import type Keycloak from 'keycloak-js'

import { setLocalToken, SSO_SESSION_FLAG, ssoClientConfig } from '.'

const PENDING = 'seisra-sso-pending'
/** Message for the login page after a refused SSO sign-in (read once). */
export const SSO_ERROR = 'seisra-sso-error'

const FALLBACK = 'Login SSO gagal. Coba lagi atau masuk dengan username dan password.'
// Exchange error codes (DESIGN §4.8); the API sends the Indonesian message for these.
const FROM_API = ['SSO_NO_ACCOUNT', 'ACCOUNT_DISABLED', 'EMAIL_NOT_VERIFIED', 'SSO_TOKEN_INVALID', 'SSO_UNAVAILABLE']

const store = (key: string, value: string | null, area: Storage = sessionStorage) => {
  try {
    if (value === null) area.removeItem(key)
    else area.setItem(key, value)
  } catch {
    // storage unavailable
  }
}

const read = (key: string, area: Storage = sessionStorage) => {
  try {
    return area.getItem(key)
  } catch {
    return null
  }
}

/** keycloak-js for the configured realm; init also completes a sign-in callback in the URL. */
const keycloakClient = async (): Promise<Keycloak | null> => {
  const config = ssoClientConfig()
  if (!config) return null
  const [url, realm] = config.issuer.split('/realms/')
  const { default: KeycloakClient } = await import('keycloak-js') // only loaded when SSO is used
  const client = new KeycloakClient({ url, realm, clientId: config.client_id })
  await client.init({ pkceMethod: 'S256', checkLoginIframe: false })
  return client
}

const exchange = async (accessToken: string) => {
  const { data } = await api<LoginResponse>({
    method: 'POST',
    url: '/auth/sso/exchange',
    data: { access_token: accessToken }
  })
  if (!data.data) throw new Error('empty exchange response')
  setLocalToken(data.data.access_token)
  store(SSO_SESSION_FLAG, '1', localStorage)
}

const reason = (error: unknown) => {
  const body = (error as AxiosError<{ code?: string; message?: string }>)?.response?.data
  return body?.code && FROM_API.includes(body.code) && body.message ? body.message : FALLBACK
}

/** "Masuk dengan SSO": off to Keycloak, back to the app's root. */
export const startSso = async () => {
  store(SSO_ERROR, null)
  if (IS_PREVIEW) {
    // Preview has no Keycloak: the mock exchange answers like a successful sign-in.
    await exchange('preview-sso-token').catch((error) => store(SSO_ERROR, reason(error)))
    location.reload()
    return
  }
  store(PENDING, '1')
  try {
    const client = await keycloakClient()
    await client?.login({ redirectUri: `${location.origin}/` })
  } catch {
    store(PENDING, null)
    store(SSO_ERROR, 'Server SSO tidak dapat dihubungi. Masuk dengan username dan password.')
    location.reload()
  }
}

/** Run once at boot: finish a sign-in that came back from Keycloak. */
export const finishSsoSignIn = async () => {
  if (read(PENDING) !== '1') return
  store(PENDING, null)
  if (!ssoClientConfig()) return
  try {
    const client = await keycloakClient()
    const token = client?.authenticated ? client.token : undefined
    client?.clearToken() // the app keeps only its own token
    if (!token) {
      store(SSO_ERROR, 'Login SSO dibatalkan.')
      return
    }
    await exchange(token)
  } catch (error) {
    store(SSO_ERROR, reason(error))
  }
}

/** Logout of a session that came from SSO also ends the Keycloak session. */
export const endSsoSession = async () => {
  try {
    const client = await keycloakClient()
    if (client) {
      await client.logout({ redirectUri: `${location.origin}/` })
      return
    }
  } catch {
    // Keycloak unreachable: the local session is already gone
  }
  location.reload()
}

/** The message left by a refused SSO sign-in, once. */
export const takeSsoError = () => {
  const message = read(SSO_ERROR)
  store(SSO_ERROR, null)
  return message
}
