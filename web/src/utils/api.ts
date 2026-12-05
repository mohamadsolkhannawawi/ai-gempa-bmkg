import axios, { AxiosError } from 'axios'

import { freshToken, getAccessToken, isOidc, login, logout } from '../auth'
import { API_BASE_URL } from '../constants/env'

const api = axios.create({
  baseURL: API_BASE_URL
})

api.interceptors.request.use(async (config) => {
  const token = await freshToken()

  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`
  }

  return config
})

api.interceptors.response.use(
  (response) => {
    return response
  },
  (error: AxiosError) => {
    // An expired or revoked session: start over at the login screen
    if (error.response?.status === 401 && getAccessToken()) {
      if (isOidc()) login()
      else logout()
    }

    return Promise.reject(error)
  }
)

export default api
