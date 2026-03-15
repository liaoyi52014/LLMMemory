import api from './client'

export const memoriesApi = {
  getAll: (level?: number, skip = 0, limit = 20) =>
    api.get('/memories', { params: { level, skip, limit } }),

  get: (id: string) => api.get(`/memories/${id}`),

  create: (data: { content: string; summary?: string; level: number; importance: number }) =>
    api.post('/memories', data),

  update: (id: string, data: { content?: string; summary?: string; importance?: number }) =>
    api.put(`/memories/${id}`, data),

  delete: (id: string) => api.delete(`/memories/${id}`),

  updateLevel: (id: string, level: number) =>
    api.patch(`/memories/${id}/level`, { level }),

  search: (query: string, level?: number, limit = 10) =>
    api.post('/search', { query, level, limit }),
}
