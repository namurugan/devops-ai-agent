import axios from 'axios'

// Use environment variable, or default to localhost for development
// Empty string means use relative URLs (for Docker with nginx proxy)
const envApiUrl = import.meta.env.VITE_API_URL
const API_BASE_URL = envApiUrl === undefined ? 'http://localhost:8000' : envApiUrl

const api = axios.create({
  baseURL: API_BASE_URL, // Empty string = relative URLs (uses nginx proxy)
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add request interceptor to log all requests
api.interceptors.request.use(
  (config) => {
    console.log('API Request:', {
      method: config.method?.toUpperCase(),
      url: config.url,
      baseURL: config.baseURL,
      fullURL: `${config.baseURL}${config.url}`,
      data: config.data,
    })
    return config
  },
  (error) => {
    console.error('Request Error:', error)
    return Promise.reject(error)
  }
)

// Add response interceptor to log all responses
api.interceptors.response.use(
  (response) => {
    console.log('API Response:', {
      status: response.status,
      statusText: response.statusText,
      url: response.config.url,
      data: response.data,
    })
    return response
  },
  (error) => {
    console.error('API Error:', {
      message: error.message,
      status: error.response?.status,
      statusText: error.response?.statusText,
      url: error.config?.url,
      fullURL: error.config ? `${error.config.baseURL}${error.config.url}` : 'unknown',
      data: error.response?.data,
      headers: error.response?.headers,
    })
    return Promise.reject(error)
  }
)

export const getTasks = async (filters = {}) => {
  const params = new URLSearchParams()
  if (filters.status) params.append('status', filters.status)
  if (filters.priority) params.append('priority', filters.priority)
  
  const response = await api.get(`/api/tasks?${params.toString()}`)
  return response.data
}

export const getTask = async (id) => {
  const response = await api.get(`/api/tasks/${id}`)
  return response.data
}

export const createTask = async (task) => {
  const response = await api.post('/api/tasks', task)
  return response.data
}

export const updateTask = async (id, task) => {
  const response = await api.put(`/api/tasks/${id}`, task)
  return response.data
}

export const deleteTask = async (id) => {
  await api.delete(`/api/tasks/${id}`)
}

// Build Phase API
const BUILD_API_BASE_URL = 'http://localhost:8001'

const buildApi = axios.create({
  baseURL: BUILD_API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const executeBuild = async (projectPath, buildType, buildCommand) => {
  // Map 'all' to 'both' as the API expects 'both' for frontend + backend
  const mappedBuildType = buildType === 'all' ? 'both' : buildType || 'frontend'
  
  // Step 1: Execute the build
  const buildResponse = await buildApi.post('/api/build/build', {
    project_path: projectPath || '..',
    build_type: mappedBuildType,
    build_command: buildCommand
  })
  
  const buildResult = buildResponse.data
  
  // Ensure buildResult has required fields
  const formattedResult = {
    success: buildResult.success || false,
    build_type: buildResult.build_type || mappedBuildType,
    build_log: buildResult.build_log || '',
    errors: buildResult.errors || [],
    warnings: buildResult.warnings || [],
    artifacts: buildResult.artifacts || [],
    timestamp: buildResult.timestamp || new Date().toISOString(),
    ...buildResult
  }
  
  // Step 2: If build failed or has errors, automatically get AI suggestions
  if (!formattedResult.success || (formattedResult.errors && formattedResult.errors.length > 0)) {
    try {
      const suggestionResponse = await buildApi.post('/api/build/suggestion', {
        build_response: formattedResult
      })
      
      const suggestionData = suggestionResponse.data
      
      // Format the response to match what BuildResults expects
      if (suggestionData.suggestion && suggestionData.status !== 'no_issues') {
        // Transform AI suggestion into fix_suggestions format
        const fixSuggestions = [{
          error: {
            message: suggestionData.error_message || formattedResult.errors?.[0]?.message || 'Build error',
            type: 'Build Error'
          },
          suggestion: suggestionData.suggestion,
          ai_interaction: {
            model_used: suggestionData.model_used || 'unknown',
            prompt_sent: suggestionData.prompt_sent || '',
            raw_response: suggestionData.raw_response || '',
            timestamp: suggestionData.timestamp || new Date().toISOString()
          }
        }]
        
        // Merge build result with AI suggestions
        return {
          ...formattedResult,
          fix_suggestions: fixSuggestions,
          ai_analysis: {
            status: formattedResult.errors && formattedResult.errors.length > 0 ? 'error' : 'warning',
            errors: formattedResult.errors || [],
            warnings: formattedResult.warnings || []
          },
          ai_interaction_details: fixSuggestions.map(s => s.ai_interaction)
        }
      } else if (suggestionData.status === 'no_issues') {
        // Build succeeded, no suggestions needed
        return {
          ...formattedResult,
          fix_suggestions: [],
          ai_analysis: {
            status: 'success',
            errors: [],
            warnings: formattedResult.warnings || []
          }
        }
      }
    } catch (suggestionError) {
      console.warn('Failed to get AI suggestions:', suggestionError)
      // Return build result without suggestions if AI service fails
      return {
        ...formattedResult,
        fix_suggestions: [],
        ai_analysis: {
          status: formattedResult.errors && formattedResult.errors.length > 0 ? 'error' : 'warning',
          errors: formattedResult.errors || [],
          warnings: formattedResult.warnings || []
        }
      }
    }
  }
  
  // Return build result for successful builds (with or without suggestions)
  return {
    ...formattedResult,
    fix_suggestions: [],
    ai_analysis: {
      status: 'success',
      errors: [],
      warnings: formattedResult.warnings || []
    }
  }
}

export const analyzeBuildLog = async (buildLog, buildType) => {
  const response = await buildApi.post('/api/build/analyze-log', {
    build_log: buildLog,
    build_type: buildType || 'frontend'
  })
  return response.data
}

export const predictBuildFailure = async (buildLog, buildType) => {
  const response = await buildApi.post('/api/build/predict-failure', {
    build_log: buildLog,
    build_type: buildType || 'frontend'
  })
  return response.data
}

// Docker Deployment API - runs on separate port 8003
const DOCKER_API_BASE_URL = 'http://localhost:8003'

const dockerApi = axios.create({
  baseURL: DOCKER_API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const executeDockerDeploy = async (projectPath = '.', rebuild = true, detach = true) => {
  const response = await dockerApi.post('/api/docker/deploy', {
    project_path: projectPath,
    rebuild: rebuild,
    detach: detach
  })
  return response.data
}

// Automation AI Service API - runs on central-agent-ai port 8002
const AUTOMATION_AI_BASE_URL = 'http://localhost:8002'

const automationApi = axios.create({
  baseURL: AUTOMATION_AI_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const getLatestAutomationSuggestion = async () => {
  const response = await automationApi.get('/api/automation/suggestions/latest')
  return response.data
}

export const confirmAutomationSuggestion = async (suggestionData) => {
  const response = await automationApi.post('/api/automation/suggestions/confirm', suggestionData)
  return response.data
}

export default api



