import axios from 'axios'

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1'

export const apiClient = axios.create({
  baseURL,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
})

export async function verifyClaim(payload) {
  const { data } = await apiClient.post('/claims/verify', payload)
  return data
}

export async function fetchClaims({ limit = 50, verdict = '', search = '' } = {}) {
  const params = { limit }
  if (verdict) params.verdict = verdict
  if (search) params.search = search
  const { data } = await apiClient.get('/claims', { params })
  return data
}

export async function fetchClaimDetail(claimId) {
  const { data } = await apiClient.get(`/claims/${claimId}`)
  return data
}

export async function fetchAnalyticsSummary() {
  const { data } = await apiClient.get('/analytics/summary')
  return data
}

export async function checkHealth() {
  const { data } = await apiClient.get('/health')
  return data
}
