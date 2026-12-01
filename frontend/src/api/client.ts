const API_BASE = '/api'

export class ApiError extends Error {
  code: string
  status: number

  constructor(message: string, code: string = 'erreur_inconnue', status: number = 500) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

export async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${endpoint}`
  const headers = new Headers(options.headers || {})

  if (!headers.has('Content-Type') && options.body && typeof options.body === 'string') {
    headers.set('Content-Type', 'application/json')
  }

  options.credentials = 'include'
  options.headers = headers

  const res = await fetch(url, options)

  if (res.status === 204) {
    return {} as T
  }

  const data = await res.json().catch(() => ({}))

  if (!res.ok) {
    const errObj = data.erreur || {}
    throw new ApiError(
      errObj.message || data.detail?.erreur?.message || `Erreur serveur (${res.status})`,
      errObj.code || data.detail?.erreur?.code || 'erreur_requete',
      res.status
    )
  }

  return data as T
}

// Service Auth
export const authApi = {
  login: (identifiant: string, mot_de_passe: string) =>
    request<{ message: string; user: { id: number; identifiant: string; role: any } }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ identifiant, mot_de_passe }),
    }),
  logout: () => request<void>('/auth/logout', { method: 'POST' }),
  getMoi: () => request<any>('/moi'),
}

// Service Agent
export const agentApi = {
  getPoints: () => request<any[]>('/agent/points'),
  getConfig: () => request<any>('/agent/config'),
  syncBatch: (payload: {
    appareil_id: string
    heure_appareil: string
    evenements: Array<{ event_id: string; code: string; point_id: number; heure_locale: string }>
  }) =>
    request<any>('/agent/sync', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}

// Service Responsable
export const responsableApi = {
  getEleves: (classe?: string) =>
    request<any[]>(`/responsable/eleves${classe ? `?classe=${encodeURIComponent(classe)}` : ''}`),
  getPoints: () => request<any[]>('/responsable/points'),
  getPassages: (limit = 100, date?: string) =>
    request<any[]>(`/responsable/passages?limit=${limit}${date ? `&date=${encodeURIComponent(date)}` : ''}`),
  getAnomalies: (limit = 100, date?: string, etat?: string) => {
    const params = new URLSearchParams({ limit: String(limit) })
    if (date) params.set('date', date)
    if (etat) params.set('etat', etat)
    return request<any[]>(`/responsable/anomalies?${params.toString()}`)
  },
  resolveAnomalie: (id: number, commentaire: string) =>
    request<any>(`/responsable/anomalies/${id}/resoudre`, {
      method: 'POST',
      body: JSON.stringify({ commentaire }),
    }),
  getExceptions: () => request<any[]>('/responsable/exceptions'),
  createException: (payload: { date: string; type: string; eleve_id?: number | null; classe?: string | null }) =>
    request<any>('/responsable/exceptions', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteException: (id: number) =>
    request<any>(`/responsable/exceptions/${id}`, { method: 'DELETE' }),
  getSynthese: (classe: string, date: string) =>
    request<any>(`/responsable/synthese?classe=${encodeURIComponent(classe)}&date=${encodeURIComponent(date)}`),
  createOrReissueBadge: (eleveId: number) =>
    request<any>(`/responsable/eleves/${eleveId}/badge`, { method: 'POST' }),
  changeBadgeState: (badgeId: number, action: 'suspendre' | 'reactiver' | 'perdu' | 'revoquer') =>
    request<any>(`/responsable/badges/${badgeId}/${action}`, { method: 'POST' }),
  getParametres: () => request<any>('/responsable/parametres'),
  updateParametres: (params: any) =>
    request<any>('/responsable/parametres', {
      method: 'PUT',
      body: JSON.stringify(params),
    }),
}

// Service Parent
export const parentApi = {
  getEnfants: () => request<any[]>('/enfants'),
  getPassages: (eleveId: number) => request<any[]>(`/enfants/${eleveId}/passages`),
  getAnomalies: (eleveId: number) => request<any[]>(`/enfants/${eleveId}/anomalies`),
  getBadgeCode: (eleveId: number) => request<any>(`/enfants/${eleveId}/badge/code`),
}

// Service Notifications
export const notificationsApi = {
  getNotifications: (page = 1, limit = 20) =>
    request<{ total: number; page: number; limit: number; items: any[] }>(
      `/notifications?page=${page}&limit=${limit}`
    ),
  getUnreadCount: () => request<{ non_lues: number }>('/notifications/non-lues/count'),
  marquerLu: (notifId: number) => request<{ success: boolean }>(`/notifications/${notifId}/marquer-lu`, {
    method: 'POST',
  }),
}
