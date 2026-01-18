import React, { useState } from 'react'
import { CheckCircle, XCircle, AlertCircle, Lightbulb, Copy, ExternalLink, ChevronDown, ChevronUp, Code } from 'lucide-react'

function BuildResults({ buildResult, onClose }) {
  if (!buildResult) return null

  const [expandedInteractions, setExpandedInteractions] = useState({})

  const isSuccess = buildResult.success
  const hasSuggestions = buildResult.fix_suggestions && buildResult.fix_suggestions.length > 0
  const aiAnalysis = buildResult.ai_analysis || {}
  const errors = aiAnalysis.errors || []
  const warnings = aiAnalysis.warnings || []
  const predictions = aiAnalysis.predictions || {}
  
  // Get AI interaction details from fix_suggestions or from ai_interaction_details
  const aiInteractions = buildResult.ai_interaction_details || 
    (buildResult.fix_suggestions?.map(s => s.ai_interaction).filter(Boolean) || [])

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

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4 overflow-y-auto">
      <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className={`p-6 border-b ${isSuccess ? 'bg-green-50' : 'bg-red-50'}`}>
          <div className="flex justify-between items-start">
            <div className="flex items-center gap-3">
              {isSuccess ? (
                <CheckCircle className="text-green-600" size={32} />
              ) : (
                <XCircle className="text-red-600" size={32} />
              )}
              <div>
                <h2 className="text-2xl font-bold text-gray-800">
                  {isSuccess ? 'Build Successful' : 'Build Failed'}
                </h2>
                <p className="text-gray-600 text-sm mt-1">
                  {buildResult.build_type || 'Build'} - {new Date(buildResult.timestamp).toLocaleString()}
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="text-gray-500 hover:text-gray-700 text-2xl font-bold"
            >
              ×
            </button>
          </div>
        </div>

        <div className="p-6 space-y-6">
          {/* AI Analysis Summary */}
          {aiAnalysis && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <h3 className="font-semibold text-blue-900 mb-2 flex items-center gap-2">
                <AlertCircle size={20} />
                AI Analysis Summary
              </h3>
              <div className="grid grid-cols-3 gap-4 mt-3">
                <div>
                  <div className="text-sm text-gray-600">Status</div>
                  <div className={`font-semibold ${
                    aiAnalysis.status === 'error' ? 'text-red-600' :
                    aiAnalysis.status === 'warning' ? 'text-yellow-600' : 'text-green-600'
                  }`}>
                    {aiAnalysis.status || 'unknown'}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-gray-600">Errors Detected</div>
                  <div className="font-semibold text-red-600">{errors.length}</div>
                </div>
                <div>
                  <div className="text-sm text-gray-600">Warnings</div>
                  <div className="font-semibold text-yellow-600">{warnings.length}</div>
                </div>
              </div>
              {predictions.will_fail !== undefined && (
                <div className="mt-3 pt-3 border-t border-blue-200">
                  <div className="text-sm text-gray-600">Failure Prediction</div>
                  <div className={`font-semibold ${
                    predictions.will_fail ? 'text-red-600' : 'text-green-600'
                  }`}>
                    {predictions.will_fail ? 'Likely to fail' : 'Likely to succeed'} 
                    {predictions.failure_probability !== undefined && (
                      <span className="text-gray-600 ml-2">
                        ({Math.round(predictions.failure_probability * 100)}% probability)
                      </span>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Fix Suggestions - PROMINENTLY DISPLAYED */}
          {hasSuggestions && (
            <div className="bg-yellow-50 border-2 border-yellow-400 rounded-lg p-5">
              <h3 className="font-bold text-yellow-900 mb-4 flex items-center gap-2 text-lg">
                <Lightbulb className="text-yellow-600" size={24} />
                AI-Powered Fix Suggestions
              </h3>
              <div className="space-y-4">
                {buildResult.fix_suggestions.map((suggestion, index) => (
                  <div key={index} className="bg-white rounded-lg p-4 border border-yellow-300">
                    <div className="mb-2">
                      <div className="text-sm font-semibold text-gray-700 mb-1">Error:</div>
                      <div className="text-sm text-red-700 bg-red-50 p-2 rounded">
                        {suggestion.error?.message || suggestion.error?.type || 'Unknown error'}
                      </div>
                    </div>
                    <div className="mt-3">
                      <div className="text-sm font-semibold text-gray-700 mb-1 flex items-center justify-between">
                        <span className="flex items-center gap-2">
                          <Lightbulb size={16} className="text-yellow-600" />
                          Raw Suggestion (from AI Model):
                        </span>
                        <button
                          onClick={() => copyToClipboard(suggestion.suggestion || '')}
                          className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
                        >
                          <Copy size={14} />
                          Copy
                        </button>
                      </div>
                      <div className="text-sm text-gray-800 bg-gray-50 p-4 rounded border-2 border-gray-300 whitespace-pre-wrap break-words font-mono">
                        {suggestion.suggestion || 'No suggestion available'}
                      </div>
                    </div>
                    
                    {/* AI Interaction Details for this suggestion */}
                    {suggestion.ai_interaction && (
                      <div className="mt-3 pt-3 border-t border-yellow-200">
                        <button
                          onClick={() => toggleInteraction(index)}
                          className="flex items-center gap-2 text-sm font-semibold text-blue-700 hover:text-blue-900"
                        >
                          <Code size={16} />
                          {expandedInteractions[index] ? 'Hide' : 'Show'} AI Model Interaction Details
                          {expandedInteractions[index] ? (
                            <ChevronUp size={16} />
                          ) : (
                            <ChevronDown size={16} />
                          )}
                        </button>
                        
                        {expandedInteractions[index] && (
                          <div className="mt-3 space-y-3 bg-gray-50 p-3 rounded">
                            <div>
                              <div className="text-xs font-semibold text-gray-600 mb-1">Model Used:</div>
                              <div className="text-sm text-gray-800 font-mono">
                                {suggestion.ai_interaction.model_used}
                              </div>
                            </div>
                            
                            <div>
                              <div className="text-xs font-semibold text-gray-600 mb-1 flex items-center justify-between">
                                <span>Prompt Sent to Model:</span>
                                <button
                                  onClick={() => copyToClipboard(suggestion.ai_interaction.prompt_sent)}
                                  className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
                                >
                                  <Copy size={12} />
                                  Copy
                                </button>
                              </div>
                              <div className="bg-gray-900 text-green-400 p-3 rounded font-mono text-xs overflow-x-auto max-h-48 overflow-y-auto">
                                <pre className="whitespace-pre-wrap">{suggestion.ai_interaction.prompt_sent}</pre>
                              </div>
                            </div>
                            
                            <div>
                              <div className="text-xs font-semibold text-gray-600 mb-1 flex items-center justify-between">
                                <span>Raw Response from Model:</span>
                                <button
                                  onClick={() => copyToClipboard(suggestion.ai_interaction.raw_response)}
                                  className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
                                >
                                  <Copy size={12} />
                                  Copy
                                </button>
                              </div>
                              <div className="bg-gray-900 text-blue-400 p-3 rounded font-mono text-xs overflow-x-auto max-h-48 overflow-y-auto">
                                <pre className="whitespace-pre-wrap">{suggestion.ai_interaction.raw_response}</pre>
                              </div>
                            </div>
                            
                            <div>
                              <div className="text-xs font-semibold text-gray-600 mb-1">Raw Suggestion (from AI Model):</div>
                              <div className="bg-white p-3 rounded border border-gray-300 text-sm text-gray-800 font-mono whitespace-pre-wrap">
                                {suggestion.suggestion}
                              </div>
                            </div>
                            
                            <div className="text-xs text-gray-500 pt-2 border-t border-gray-300">
                              Timestamp: {new Date(suggestion.ai_interaction.timestamp).toLocaleString()}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* AI Interaction Details Section (if available separately) */}
          {aiInteractions.length > 0 && !hasSuggestions && (
            <div className="bg-purple-50 border border-purple-200 rounded-lg p-5">
              <h3 className="font-bold text-purple-900 mb-4 flex items-center gap-2 text-lg">
                <Code size={24} />
                AI Model Interaction Details
              </h3>
              <div className="space-y-4">
                {aiInteractions.map((interaction, index) => (
                  <div key={index} className="bg-white rounded-lg p-4 border border-purple-300">
                    <button
                      onClick={() => toggleInteraction(`detail-${index}`)}
                      className="w-full flex items-center justify-between text-sm font-semibold text-purple-700 hover:text-purple-900 mb-2"
                    >
                      <span className="flex items-center gap-2">
                        <Code size={16} />
                        {interaction.model_used} - {new Date(interaction.timestamp).toLocaleString()}
                      </span>
                      {expandedInteractions[`detail-${index}`] ? (
                        <ChevronUp size={16} />
                      ) : (
                        <ChevronDown size={16} />
                      )}
                    </button>
                    
                    {expandedInteractions[`detail-${index}`] && (
                      <div className="mt-3 space-y-3">
                        <div>
                          <div className="text-xs font-semibold text-gray-600 mb-1 flex items-center justify-between">
                            <span>Prompt Sent:</span>
                            <button
                              onClick={() => copyToClipboard(interaction.prompt_sent)}
                              className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
                            >
                              <Copy size={12} />
                              Copy
                            </button>
                          </div>
                          <div className="bg-gray-900 text-green-400 p-3 rounded font-mono text-xs overflow-x-auto max-h-48 overflow-y-auto">
                            <pre className="whitespace-pre-wrap">{interaction.prompt_sent}</pre>
                          </div>
                        </div>
                        
                        <div>
                          <div className="text-xs font-semibold text-gray-600 mb-1 flex items-center justify-between">
                            <span>Raw Response:</span>
                            <button
                              onClick={() => copyToClipboard(interaction.raw_response)}
                              className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1"
                            >
                              <Copy size={12} />
                              Copy
                            </button>
                          </div>
                          <div className="bg-gray-900 text-blue-400 p-3 rounded font-mono text-xs overflow-x-auto max-h-48 overflow-y-auto">
                            <pre className="whitespace-pre-wrap">{interaction.raw_response}</pre>
                          </div>
                        </div>
                        
                        <div>
                          <div className="text-xs font-semibold text-gray-600 mb-1">Raw Suggestion (from AI Model):</div>
                          <div className="bg-white p-3 rounded border border-gray-300 text-sm text-gray-800 font-mono whitespace-pre-wrap">
                            {interaction.suggestion || 'N/A'}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Errors List */}
          {errors.length > 0 && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4">
              <h3 className="font-semibold text-red-900 mb-3">Detected Errors</h3>
              <div className="space-y-2">
                {errors.map((error, index) => (
                  <div key={index} className="bg-white rounded p-3 border border-red-200">
                    <div className="text-sm font-semibold text-red-700">{error.type}</div>
                    <div className="text-sm text-gray-700 mt-1">{error.message}</div>
                    {error.line && (
                      <div className="text-xs text-gray-500 mt-1">Line: {error.line}</div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Warnings List */}
          {warnings.length > 0 && (
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
              <h3 className="font-semibold text-yellow-900 mb-3">Warnings</h3>
              <div className="space-y-2">
                {warnings.map((warning, index) => (
                  <div key={index} className="bg-white rounded p-3 border border-yellow-200">
                    <div className="text-sm font-semibold text-yellow-700">{warning.type}</div>
                    <div className="text-sm text-gray-700 mt-1">{warning.message}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Build Error (if no AI errors but build failed) */}
          {!isSuccess && buildResult.error && errors.length === 0 && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4">
              <h3 className="font-semibold text-red-900 mb-2">Build Error</h3>
              <div className="bg-white rounded p-3 border border-red-200">
                <div className="text-sm text-gray-700 whitespace-pre-wrap">
                  {buildResult.error}
                </div>
              </div>
            </div>
          )}

          {/* Build Log */}
          {buildResult.build_log && (
            <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-center mb-3">
                <h3 className="font-semibold text-gray-900">Build Log</h3>
                <button
                  onClick={() => copyToClipboard(buildResult.build_log)}
                  className="flex items-center gap-1 text-sm text-gray-600 hover:text-gray-800"
                >
                  <Copy size={16} />
                  Copy
                </button>
              </div>
              <div className="bg-gray-900 text-green-400 p-4 rounded font-mono text-xs overflow-x-auto max-h-64 overflow-y-auto">
                <pre className="whitespace-pre-wrap">{buildResult.build_log}</pre>
              </div>
            </div>
          )}

          {/* Artifacts */}
          {buildResult.artifacts && buildResult.artifacts.length > 0 && (
            <div className="bg-green-50 border border-green-200 rounded-lg p-4">
              <h3 className="font-semibold text-green-900 mb-3">Build Artifacts</h3>
              <div className="space-y-2">
                {buildResult.artifacts.map((artifact, index) => (
                  <div key={index} className="flex items-center gap-2 text-sm text-gray-700">
                    <ExternalLink size={16} />
                    <span>{artifact}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default BuildResults

