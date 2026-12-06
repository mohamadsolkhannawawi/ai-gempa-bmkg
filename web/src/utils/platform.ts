import { Role } from '@src/types/platform'
import { AxiosError } from 'axios'

const number = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 3 })
const integer = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 })

export const fmtCredits = (value?: number | null) => (value === undefined || value === null ? '—' : number.format(value))
export const fmtIdr = (value?: number | null) =>
  value === undefined || value === null ? '—' : value === 0 ? 'Rp 0' : `Rp ${integer.format(value)}`
export const fmtDate = (value?: string | null, withTime = false) =>
  value
    ? new Date(value).toLocaleString('id-ID', withTime
        ? { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }
        : { day: 'numeric', month: 'short', year: 'numeric' })
    : '—'

export const ROLE_LABEL: Record<Role, string> = {
  superadmin: 'Superadmin',
  org_admin: 'Admin organisasi',
  operator: 'Operator',
  viewer: 'Viewer'
}

/** Password policy enforced by the API (it answers 400 VALIDATION_ERROR with the exact reason). */
export const PASSWORD_POLICY = 'Minimal 8 karakter, berisi huruf dan angka, dan tidak memuat username.'

/** Invoice status: label and badge class. */
export const INVOICE_STATUS = {
  pending: ['Menunggu', 'badge-warning'],
  paid: ['Lunas', 'badge-success'],
  void: ['Batal', 'badge-ghost']
} as const

/** Connection status of a station as /station/org reports it. */
export const STATION_STATUS_LABEL = { online: 'Online', late: 'Terlambat', offline: 'Mati', unknown: '—' }
export const STATION_STATUS_CLASS = { online: 'badge-success', late: 'badge-warning', offline: 'badge-error', unknown: 'badge-ghost' }

export const ADMIN_ROLES: Role[] = ['superadmin', 'org_admin']
export const WRITE_ROLES: Role[] = ['superadmin', 'org_admin', 'operator']

export const hasRole = (role: string | undefined, roles: Role[]) => !!role && roles.includes(role as Role)

/** The message the API sent with an error, or a generic one. */
export const apiError = (error: unknown, fallback = 'Terjadi kesalahan') => {
  const data = (error as AxiosError<{ message?: string; code?: string | number }>)?.response?.data
  return data?.message || fallback
}

export const apiErrorCode = (error: unknown) =>
  (error as AxiosError<{ code?: string | number }>)?.response?.data?.code
