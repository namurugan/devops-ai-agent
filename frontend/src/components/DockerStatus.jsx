import React, { useState, useEffect } from 'react'
import { CheckCircle, XCircle, AlertCircle, Lightbulb, Copy, RefreshCw, Code, ChevronDown, ChevronUp } from 'lucide-react'
import { executeDockerDeploy } from '../services/api'
import BuildResults from './BuildResults'

function DockerStatus() {
  const [deploymentStatus, setDeploymentStatus] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [expandedInteractions, setExpandedInteractions] = useState({})

  const handleDeploy = async () => {
    setLoading(true)
    setError(null)
    setDeploymentStatus(null)

    try {
      const result = await executeDockerDeploy('..', true, true)
      setDeploymentStatus(result)
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Docker deployment failed')
      console.error('Docker deployment error:', err)
    } finally {
      setLoading(false)
    }
  }

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text)
    alert('Copied to clipboard!')
  }

  const toggleInteraction = (index) => {
    setExpandedInteractions(prev => ({
      ...prev,
      [index]: !prev[index]
    }))
  }

  // Convert deployment result to BuildResults format for display
  const getBuildResultFormat = () => {
    if (!deploymentStatus) return null

    return {
      success: deploymentStatus.success,
      build_type: 'docker',
      build_log: deploymentStatus.build_log || '',
      error: deploymentStatus.error,
      fix_suggestions: deploymentStatus.fix_suggestions || [],
      ai_analysis: deploymentStatus.ai_analysis || {},
      timestamp: deploymentStatus.timestamp,
      ai_interaction_details: deploymentStatus.fix_suggestions?.map(s => s.ai_interaction).filter(Boolean) || []
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-md p-6">
      <h2 className="text-2xl font-bold text-gray-800 mb-4">Docker Deployment Status</h2>
      
      {/* Deployment Controls */}
      <div className="mb-6">
        <button
          onClick={handleDeploy}
          disabled={loading}
          className="flex items-center gap-2 bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700 transition-colors disabled:bg-gray-400 disabled:cursor-not-allowed"
        >
          {loading ? (
            <>
              <RefreshCw className="animate-spin" size={20} />
              Deploying...
            </>
          ) : (
            <>
              <RefreshCw size={20} />
              Deploy Docker Containers
            </>
          )}
        </button>
      </div>

      {/* Error Display */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
          <div className="flex items-center gap-2 text-red-800">
            <AlertCircle size={20} />
            <span className="font-semibold">Error</span>
          </div>
          <p className="text-red-700 mt-2">{error}</p>
        </div>
      )}

      {/* Deployment Status Summary */}
      {deploymentStatus && (
        <div className={`mb-6 p-4 rounded-lg border-2 ${
          deploymentStatus.success 
            ? 'bg-green-50 border-green-400' 
            : 'bg-red-50 border-red-400'
        }`}>
          <div className="flex items-center gap-3 mb-2">
            {deploymentStatus.success ? (
              <CheckCircle className="text-green-600" size={32} />
            ) : (
              <XCircle className="text-red-600" size={32} />
            )}
            <div>
              <h3 className="text-xl font-bold text-gray-800">
                {deploymentStatus.success ? 'Deployment Successful' : 'Deployment Failed'}
              </h3>
              <p className="text-sm text-gray-600">
                {new Date(deploymentStatus.timestamp).toLocaleString()}
              </p>
            </div>
          </div>

          {/* Show AI suggestions if available */}
          {deploymentStatus.fix_suggestions && deploymentStatus.fix_suggestions.length > 0 && (
            <div className="mt-4 bg-yellow-50 border border-yellow-300 rounded-lg p-4">
              <h4 className="font-semibold text-yellow-900 mb-3 flex items-center gap-2">
                <Lightbulb className="text-yellow-600" size={20} />
                AI-Powered Fix Suggestions ({deploymentStatus.fix_suggestions.length})
              </h4>
              <p className="text-sm text-yellow-800 mb-3">
                Click "View Details" below to see full suggestions and deployment logs.
              </p>
            </div>
          )}
        </div>
      )}

      {/* Detailed Results Modal */}
      {deploymentStatus && getBuildResultFormat() && (
        <BuildResults
          buildResult={getBuildResultFormat()}
          onClose={() => setDeploymentStatus(null)}
        />
      )}

      {/* Info */}
      <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <p className="text-sm text-blue-800">
          <strong>Note:</strong> When deployment fails, AI-powered suggestions are automatically generated and displayed.
          The deployment API automatically calls the central-agent-ai service if errors are detected.
        </p>
      </div>
    </div>
  )
}

export default DockerStatus

