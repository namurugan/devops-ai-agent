import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8002'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 120000, // 2 minutes timeout for LLM responses
})

export const getSuggestion = async (buildResponse) => {
  const response = await api.post('/api/build/suggestions/get', {
    build_response: buildResponse,
  })
  return response.data
}

export const confirmSuggestion = async (suggestionData) => {
  const response = await api.post('/api/build/suggestions/confirm', suggestionData)
  return response.data
}

export const getLatestSuggestion = async () => {
  const response = await api.get('/api/build/suggestions/latest')
  return response.data
}

// Docker-specific API functions (do not modify build functions above)
export const getLatestDockerSuggestion = async () => {
  const response = await api.get('/api/docker/suggestions/latest')
  return response.data
}

export const confirmDockerSuggestion = async (suggestionData) => {
  const response = await api.post('/api/docker/suggestions/confirm', suggestionData)
  return response.data
}

// Automation-specific API functions
export const getLatestAutomationSuggestion = async () => {
  const response = await api.get('/api/automation/suggestions/latest')
  return response.data
}

export const confirmAutomationSuggestion = async (suggestionData) => {
  const response = await api.post('/api/automation/suggestions/confirm', suggestionData)
  return response.data
}

