import React, { useState } from 'react'
import { Play, Loader, AlertCircle } from 'lucide-react'
import { executeBuild } from '../services/api'
import BuildResults from './BuildResults'

function BuildPanel() {
  const [loading, setLoading] = useState(false)
  const [buildResult, setBuildResult] = useState(null)
  const [error, setError] = useState(null)
  const [buildType, setBuildType] = useState('all')
  const [projectPath, setProjectPath] = useState('..')

  const handleBuild = async () => {
    setLoading(true)
    setError(null)
    setBuildResult(null)

    try {
      const result = await executeBuild(projectPath, buildType)
      setBuildResult(result)
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Build execution failed')
      console.error('Build error:', err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-md p-6">
      <h2 className="text-2xl font-bold text-gray-800 mb-4">Build Phase</h2>
      
      {/* Build Controls */}
      <div className="space-y-4 mb-6">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Build Type
          </label>
          <select
            value={buildType}
            onChange={(e) => setBuildType(e.target.value)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-600 focus:border-transparent"
            disabled={loading}
          >
            <option value="all">All (Frontend + Backend)</option>
            <option value="frontend">Frontend Only</option>
            <option value="backend">Backend Only</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Project Path
          </label>
          <input
            type="text"
            value={projectPath}
            onChange={(e) => setProjectPath(e.target.value)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-600 focus:border-transparent"
            placeholder=".."
            disabled={loading}
          />
        </div>

        <button
          onClick={handleBuild}
          disabled={loading}
          className="w-full flex items-center justify-center gap-2 bg-primary-600 text-white px-6 py-3 rounded-lg hover:bg-primary-700 transition-colors disabled:bg-gray-400 disabled:cursor-not-allowed"
        >
          {loading ? (
            <>
              <Loader className="animate-spin" size={20} />
              Building...
            </>
          ) : (
            <>
              <Play size={20} />
              Start Build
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

      {/* Build Results Modal */}
      {buildResult && (
        <BuildResults
          buildResult={buildResult}
          onClose={() => setBuildResult(null)}
        />
      )}

      {/* Info */}
      <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <p className="text-sm text-blue-800">
          <strong>Note:</strong> When a build fails, AI-powered suggestions will be automatically generated and displayed.
          Check the "AI-Powered Fix Suggestions" section for actionable solutions.
        </p>
      </div>
    </div>
  )
}

export default BuildPanel

