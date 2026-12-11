/**
 * Login provider seam (PRD D11). `local`: the app's own token in a cookie, set by the login
 * form. `oidc`: Keycloak through keycloak-js (Authorization Code + PKCE S256, tokens kept in
 * memory and refreshed before they expire). The backend says which one via /auth/config.
 * `local` may also offer SSO next to the form (PRD D14, `sso` in /auth/config): see ./sso.ts.
 */
import Cookies from 'js-cookie'
import type Keycloak from 'keycloak-js'

import { API_BASE_URL } from '../constants/env'

const COOKIE = 'access_token'
const MIN_VALIDITY_SEC = 30

let keycloak: Keycloak | null = null
let signupOpen = false
let ssoClient: SsoClient | null = null

/** Keycloak realm and client the login page signs in with (local mode with SSO, PRD D14). */
export interface SsoClient {
  issuer: string
  client_id: string
}

export const isOidc = () => keycloak !== null

/** Self sign-up is open (/auth/config `allow_signup`). */
export const signupAllowed = () => signupOpen

/** Local mode with "Masuk dengan SSO" next to the password form (/auth/config `sso`). */
export const ssoClientConfig = (): SsoClient | null => ssoClient

export const getAccessToken = (): string | undefined => (keycloak ? keycloak.token : Cookies.get(COOKIE))

/** Local mode only: keep the token from /user/login. */
export const setLocalToken = (token: string) => {
  forgetActivity()
  Cookies.set(COOKIE, token, { expires: 1, sameSite: 'strict' })
}

/** A new session starts its idle clock fresh (see hooks/use-idle-logout.ts). */
const forgetActivity = () => {
  try {
    localStorage.removeItem('seisra-last-activity')
  } catch {
    // storage unavailable: nothing to forget
  }
}

/** Refresh the Keycloak token if it expires within 30 s; no-op in local mode. */
export const freshToken = async () => {
  if (keycloak) await keycloak.updateToken(MIN_VALIDITY_SEC).catch(() => keycloak?.login())
  return getAccessToken()
}

export const login = () => keycloak?.login()

/** Set by ./sso.ts when the local session came from SSO, so logout also ends the Keycloak one. */
export const SSO_SESSION_FLAG = 'seisra-sso-session'

export const logout = () => {
  forgetActivity()
  if (keycloak) return keycloak.logout({ redirectUri: location.origin })
  Cookies.remove(COOKIE)
  let viaSso = false
  try {
    viaSso = localStorage.getItem(SSO_SESSION_FLAG) === '1'
    localStorage.removeItem(SSO_SESSION_FLAG)
  } catch {
    // storage unavailable
  }
  if (viaSso && ssoClient) {
    void import('./sso').then((m) => m.endSsoSession())
    return
  }
  location.reload()
}

/** Keycloak Account Console (profile, password, sessions) in oidc mode. */
export const accountUrl = () => keycloak?.createAccountUrl()

/** Read /auth/config and, for oidc, restore an existing Keycloak session without a redirect. */
export const initAuth = async () => {
  const response = await fetch(`${API_BASE_URL}/auth/config`).catch(() => null)
  const config = response?.ok ? (await response.json()).data : null
  signupOpen = config?.allow_signup === true
  if (config?.provider !== 'oidc') {
    ssoClient = config?.sso?.issuer && config?.sso?.client_id ? config.sso : null
    return
  }

  const [url, realm] = String(config.issuer).split('/realms/')
  const { default: KeycloakClient } = await import('keycloak-js') // only oidc deployments load it
  keycloak = new KeycloakClient({ url, realm, clientId: config.client_id })
  keycloak.onTokenExpired = () => void freshToken()
  await keycloak.init({
    onLoad: 'check-sso',
    pkceMethod: 'S256',
    silentCheckSsoRedirectUri: `${location.origin}/silent-check-sso.html`,
    checkLoginIframe: false
  })
}
