import api from './client'

export const authApi = {
  register: (username: string, password: string) =>
    api.post('/auth/register', { username, password }),

  login: (username: string, password: string) =>
    api.post('/auth/login', { username, password }),

  logout: (token: string) =>
    api.post('/auth/logout', { token }),
}
