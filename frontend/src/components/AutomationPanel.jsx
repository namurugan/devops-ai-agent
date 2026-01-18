import React, { useState, useEffect, useRef } from 'react'
import { Loader, Lightbulb, CheckCircle, XCircle, Copy, ChevronDown, ChevronUp } from 'lucide-react'

function AutomationPanel() {
  const [automationSuggestion, setAutomationSuggestion] = useState(null)
  const [loading, setLoading] = useState(false)
  const [expandedDetails, setExpandedDetails] = useState(false)
  const pollingIntervalRef = useRef(null)
  const lastTimestampRef = useRef(null)

  useEffect(() => {
    const checkLatestSuggestion = async () => {
      try {
        const { getLatestAutomationSuggestion } = await import('../services/api')
        const latest = await getLatestAutomationSuggestion().catch((err) => {
          console.error('Error fetching automation suggestion:', err)
          return { 
            request_in_progress: false, 
            has_suggestion: false,
            error: err.message || 'Failed to fetch suggestion'
          }
        })

        // Check if request is in progress
        const requestInProgress = !!latest.request_in_progress
        const hasSuggestion = latest.has_suggestion && latest.suggestion && latest.timestamp

        // Show loader when request is in progress
        if (requestInProgress && !hasSuggestion) {
          setLoading(true)
        }

        // Update suggestion if we have a new one
        if (hasSuggestion && latest.timestamp) {
          const timestampStr = latest.timestamp.toString()
          const lastTimestampStr = lastTimestampRef.current ? lastTimestampRef.current.toString() : null

          if (timestampStr !== lastTimestampStr) {
            lastTimestampRef.current = timestampStr
            setAutomationSuggestion(latest.suggestion)
            setLoading(false)
          }
        } else if (!requestInProgress) {
          // Only stop loading if request is not in progress
          setLoading(false)
        }
      } catch (err) {
        console.error('Error checking automation suggestion:', err)
        setLoading(false)
      }
    }

    // Poll every 500ms for faster UI updates
    pollingIntervalRef.current = setInterval(checkLatestSuggestion, 500)
    
    // Initial check
    checkLatestSuggestion()

    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current)
      }
    }
  }, [])

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text)
    alert('Copied to clipboard!')
  }

  const handleConfirmSuggestion = async () => {
    if (!automationSuggestion) return

    try {
      const { confirmAutomationSuggestion } = await import('../services/api')
      await confirmAutomationSuggestion({
        error_message: automationSuggestion.error_message || '',
        suggestion: automationSuggestion.suggestion || '',
        build_type: 'automation',
        model_used: automationSuggestion.model_used || '',
        prompt_sent: automationSuggestion.prompt_sent || '',
        raw_response: automationSuggestion.raw_response || '',
        source: automationSuggestion.source || 'ai'
      })
      
      alert('Suggestion confirmed and added to RAG storage!')
      setAutomationSuggestion(null)
      lastTimestampRef.current = null
    } catch (err) {
      alert(err.response?.data?.detail || err.message || 'Failed to confirm suggestion')
      console.error('Error confirming suggestion:', err)
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-md p-6">
      <h2 className="text-2xl font-bold text-gray-800 mb-4">Automation Test Errors</h2>
      
      {/* Info */}
      <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <p className="text-sm text-blue-800">
          <strong>Note:</strong> When automation tests fail, AI-powered suggestions will be automatically generated and displayed here.
          The system monitors test failures in real-time.
        </p>
      </div>

      {/* Loading State */}
      {loading && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6 text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-yellow-600 mb-4"></div>
          <p className="text-yellow-800 font-semibold">Processing automation error with AI...</p>
          <p className="text-yellow-700 text-sm mt-2">This may take a few moments</p>
        </div>
      )}

      {/* Suggestion Display */}
      {automationSuggestion && !loading && (
        <div className="bg-yellow-50 border-2 border-yellow-400 rounded-lg p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-yellow-900 flex items-center gap-2 text-lg">
              <Lightbulb className="text-yellow-600" size={24} />
              AI-Powered Fix Suggestion
            </h3>
            <button
              onClick={() => setAutomationSuggestion(null)}
              className="text-gray-500 hover:text-gray-700 text-2xl font-bold"
            >
              ×
            </button>
          </div>

          {/* Test Info */}
          {automationSuggestion.test_name && (
            <div className="mb-3">
              <div className="text-sm font-semibold text-gray-700 mb-1">Test Name:</div>
              <div className="text-sm text-gray-800 bg-white p-2 rounded">
                {automationSuggestion.test_name}
              </div>
            </div>
          )}

          {automationSuggestion.error_type && (
            <div className="mb-3">
              <div className="text-sm font-semibold text-gray-700 mb-1">Error Type:</div>
              <div className="text-sm text-red-700 bg-red-50 p-2 rounded">
                {automationSuggestion.error_type}
              </div>
            </div>
          )}

          {/* Error Message */}
          {automationSuggestion.error_message && (
            <div className="mb-3">
              <div className="text-sm font-semibold text-gray-700 mb-1">Error:</div>
              <div className="text-sm text-red-700 bg-red-50 p-2 rounded">
                {automationSuggestion.error_message}
              </div>
            </div>
          )}

          {/* Suggestion */}
          <div className="mb-4">
            <div className="text-sm font-semibold text-gray-700 mb-1 flex items-center justify-between">
              <span className="flex items-center gap-2">
                <Lightbulb size={16} className="text-yellow-600" />
                AI Suggestion:
              </span>
              <button
                onClick={() => copyToClipboard(automationSuggestion.suggestion || '')}
                className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
              >
                <Copy size={14} />
                Copy
              </button>
            </div>
            <div className="text-sm text-gray-800 bg-white p-4 rounded border-2 border-gray-300 whitespace-pre-wrap break-words font-mono">
              {automationSuggestion.suggestion || 'No suggestion available'}
            </div>
          </div>

          {/* Expandable Details */}
          <div className="mt-3 pt-3 border-t border-yellow-200">
            <button
              onClick={() => setExpandedDetails(!expandedDetails)}
              className="flex items-center gap-2 text-sm font-semibold text-blue-700 hover:text-blue-900"
            >
              {expandedDetails ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
              {expandedDetails ? 'Hide' : 'Show'} AI Model Interaction Details
            </button>
            
            {expandedDetails && (
              <div className="mt-3 space-y-3 bg-gray-50 p-3 rounded">
                {automationSuggestion.model_used && (
                  <div>
                    <div className="text-xs font-semibold text-gray-600 mb-1">Model Used:</div>
                    <div className="text-sm text-gray-800 font-mono">
                      {automationSuggestion.model_used}
                    </div>
                  </div>
                )}
                
                {automationSuggestion.prompt_sent && (
                  <div>
                    <div className="text-xs font-semibold text-gray-600 mb-1 flex items-center justify-between">
                      <span>Prompt Sent to Model:</span>
                      <button
                        onClick={() => copyToClipboard(automationSuggestion.prompt_sent)}
                        className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
                      >
                        <Copy size={12} />
                        Copy
                      </button>
                    </div>
                    <div className="bg-gray-900 text-green-400 p-3 rounded font-mono text-xs overflow-x-auto max-h-48 overflow-y-auto">
                      <pre className="whitespace-pre-wrap">{automationSuggestion.prompt_sent}</pre>
                    </div>
                  </div>
                )}
                
                {automationSuggestion.raw_response && (
                  <div>
                    <div className="text-xs font-semibold text-gray-600 mb-1 flex items-center justify-between">
                      <span>Raw Response from Model:</span>
                      <button
                        onClick={() => copyToClipboard(automationSuggestion.raw_response)}
                        className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
                      >
                        <Copy size={12} />
                        Copy
                      </button>
                    </div>
                    <div className="bg-gray-900 text-blue-400 p-3 rounded font-mono text-xs overflow-x-auto max-h-48 overflow-y-auto">
                      <pre className="whitespace-pre-wrap">{automationSuggestion.raw_response}</pre>
                    </div>
                  </div>
                )}
                
                {automationSuggestion.timestamp && (
                  <div className="text-xs text-gray-500 pt-2 border-t border-gray-300">
                    Timestamp: {new Date(automationSuggestion.timestamp).toLocaleString()}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Confirm Button */}
          <div className="mt-4 pt-4 border-t border-yellow-200">
            <button
              onClick={handleConfirmSuggestion}
              className="w-full flex items-center justify-center gap-2 bg-green-600 text-white px-6 py-3 rounded-lg hover:bg-green-700 transition-colors"
            >
              <CheckCircle size={20} />
              Suggestion Works - Add to RAG
            </button>
          </div>
        </div>
      )}

      {/* Empty State */}
      {!automationSuggestion && !loading && (
        <div className="bg-gray-50 border border-gray-200 rounded-lg p-12 text-center">
          <p className="text-gray-500 text-lg">No automation errors detected.</p>
          <p className="text-gray-400 text-sm mt-2">
            When tests fail, AI suggestions will appear here automatically.
          </p>
        </div>
      )}
    </div>
  )
}

export default AutomationPanel

