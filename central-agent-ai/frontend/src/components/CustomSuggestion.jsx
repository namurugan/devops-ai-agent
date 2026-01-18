import { useState, useEffect, useRef } from 'react'
import { getSuggestion, confirmSuggestion } from '../services/api'
import './CustomSuggestion.css'

function CustomSuggestion({ onBack }) {
  const [issuePrompt, setIssuePrompt] = useState('')
  const [suggestion, setSuggestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [suggestionData, setSuggestionData] = useState(null)
  const [confirming, setConfirming] = useState(false)
  const [elapsedTime, setElapsedTime] = useState(0)
  const intervalRef = useRef(null)

  // Cleanup interval on unmount
  useEffect(() => {
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
      }
    }
  }, [])

  const handleGetSuggestion = async () => {
    if (!issuePrompt.trim()) {
      alert('Please enter an issue or error message')
      return
    }

    setLoading(true)
    setElapsedTime(0)
    setSuggestion('⏳ Waiting for AI to analyze the error...\n\nThis may take 15-60 seconds while the AI processes your request.\n\nPlease wait...')
    setSuggestionData(null)

    // Start elapsed time counter
    intervalRef.current = setInterval(() => {
      setElapsedTime(prev => {
        const newTime = prev + 1
        // Update loading message every 5 seconds
        if (newTime % 5 === 0 && loading) {
          setSuggestion(prevSug => {
            if (prevSug.includes('⏳')) {
              return `⏳ Waiting for AI to analyze the error...\n\nElapsed: ${newTime} seconds\nThis may take 15-60 seconds...\n\nPlease wait...`
            }
            return prevSug
          })
        }
        return newTime
      })
    }, 1000)

    try {
      // Create build response from custom prompt
      const buildResponse = {
        success: false,
        build_type: 'python',
        errors: [
          {
            message: issuePrompt,
          },
        ],
        warnings: [],
        build_log: issuePrompt,
        timestamp: new Date().toISOString(),
      }

      // Show loading message while waiting for LLM response
      setSuggestion('⏳ Waiting for AI to analyze the error and generate suggestions...\n\nThis may take 10-30 seconds...')
      
      const response = await getSuggestion(buildResponse)

      if (response.status === 'no_issues') {
        setSuggestion('No errors or warnings found. Build completed successfully.')
        setSuggestionData(null)
      } else {
        // Display structured suggestions with confidence scores if available
        if (response.suggestions && response.suggestions.length > 0) {
          const suggestionsText = response.suggestions.map((sug, idx) => {
            const conf = (sug.confidence_score * 100).toFixed(0)
            const fileInfo = sug.file_path ? `\n   File: ${sug.file_path}` : ''
            const lineInfo = sug.line_number ? ` (Line ${sug.line_number})` : ''
            return `${idx + 1}. [Confidence: ${conf}%]${fileInfo}${lineInfo}\n   ${sug.suggestion}`
          }).join('\n\n')
          setSuggestion(suggestionsText)
        } else if (response.suggestions_data && response.suggestions_data.length > 0) {
          // Fallback: use suggestions_data if suggestions not formatted
          const suggestionsText = response.suggestions_data.map((sug, idx) => {
            const conf = ((sug.confidence_score || 0) * 100).toFixed(0)
            const fileInfo = sug.file_path ? `\n   File: ${sug.file_path}` : ''
            const lineInfo = sug.line_number ? ` (Line ${sug.line_number})` : ''
            return `${idx + 1}. [Confidence: ${conf}%]${fileInfo}${lineInfo}\n   ${sug.suggestion || 'No description'}`
          }).join('\n\n')
          setSuggestion(suggestionsText)
        } else {
          setSuggestion(response.suggestion || 'No suggestion available')
        }
        setSuggestionData(response)
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Failed to get suggestion'
      setSuggestion(` Error: ${errorMsg}\n\nPlease check the console for more details.`)
      setSuggestionData(null)
      console.error('Error getting suggestion:', err)
      // Don't hide loading immediately on error - let user see the error
    } finally {
      setLoading(false)
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
        intervalRef.current = null
      }
      setElapsedTime(0)
    }
  }

  const handleConfirmSuggestion = async () => {
    if (!suggestionData || !suggestion || loading) {
      return
    }

    setConfirming(true)

    try {
      const confirmData = {
        error_message: suggestionData.error_message || issuePrompt,
        suggestion: suggestion,
        build_type: suggestionData.build_type || 'python',
        model_used: suggestionData.model_used || '',
        prompt_sent: suggestionData.prompt_sent || '',
        raw_response: suggestionData.raw_response || '',
        source: suggestionData.source || 'ai',
      }

      const response = await confirmSuggestion(confirmData)
      
      // Check if hardcoded executor was executed
      if (response.execution_result) {
        const execResult = response.execution_result
        if (execResult.executed) {
          setSuggestion(` Suggestion added to RAG successfully!\n\n Code Changes Applied:\n${execResult.message}`)
        } else {
          setSuggestion(` Suggestion added to RAG successfully!\n\nℹ  Code Execution: ${execResult.message}`)
        }
      } else {
        setSuggestion('Suggestion added to RAG successfully!')
      }
      
      setSuggestionData(null)
      
      // Clear form after successful confirmation
      setTimeout(() => {
        setIssuePrompt('')
        setSuggestion('')
        setSuggestionData(null)
      }, 4000)
    } catch (err) {
      alert(err.response?.data?.detail || err.message || 'Failed to confirm suggestion')
      console.error('Error confirming suggestion:', err)
    } finally {
      setConfirming(false)
    }
  }

  return (
    <div className="custom-suggestion-page">
      <button className="back-button" onClick={onBack}>
        ← Back
      </button>

      <h1 className="page-title">Get AI Suggestion</h1>
      <p className="page-subtitle">Enter your issue or error message below</p>

      <div className="input-container">
        <label className="input-label">Issue / Error Message:</label>
        <textarea
          className="issue-input"
          value={issuePrompt}
          onChange={(e) => setIssuePrompt(e.target.value)}
          placeholder="Enter your error message, issue description, or problem here..."
          rows={6}
        />
      </div>

      <button
        className="get-suggestion-button"
        onClick={handleGetSuggestion}
        disabled={loading || !issuePrompt.trim()}
      >
        {loading ? (
          <>
            <span className="spinner"></span>
            Fetching AI Suggestion...
          </>
        ) : (
          'Get AI Suggestion'
        )}
      </button>

      {loading && (
        <div style={{ 
          marginTop: '20px', 
          padding: '15px', 
          background: '#e3f2fd', 
          borderRadius: '5px',
          textAlign: 'center'
        }}>
          <div style={{ fontSize: '16px', marginBottom: '10px' }}>
            ⏳ Fetching AI Suggestion...
          </div>
          <div style={{ fontSize: '14px', color: '#666' }}>
            Elapsed time: {elapsedTime} seconds
          </div>
          <div style={{ fontSize: '12px', color: '#999', marginTop: '5px' }}>
            This may take 15-60 seconds. The LLM is processing your request...
          </div>
        </div>
      )}

      {suggestion && (
        <div className="suggestion-container">
          <label className="input-label">AI Suggestion:</label>
          {suggestionData?.suggestions && suggestionData.suggestions.length > 0 && (
            <div style={{ marginBottom: '10px', padding: '10px', background: '#f0f0f0', borderRadius: '5px' }}>
              <strong>Suggestions with Confidence Scores:</strong>
              {suggestionData.suggestions.map((sug, idx) => (
                <div key={idx} style={{ marginTop: '10px', padding: '8px', background: 'white', borderRadius: '3px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '5px' }}>
                    <strong>Suggestion {idx + 1}</strong>
                    <span style={{ 
                      padding: '3px 8px', 
                      background: sug.confidence_score >= 0.8 ? '#4CAF50' : sug.confidence_score >= 0.6 ? '#FF9800' : '#f44336',
                      color: 'white',
                      borderRadius: '3px',
                      fontSize: '12px'
                    }}>
                      Confidence: {(sug.confidence_score * 100).toFixed(0)}%
                    </span>
                  </div>
                  {sug.file_path && (
                    <div style={{ fontSize: '12px', color: '#666', marginBottom: '5px' }}>
                       File: {sug.file_path}{sug.line_number ? ` (Line ${sug.line_number})` : ''}
                    </div>
                  )}
                  <div style={{ fontSize: '14px' }}>{sug.suggestion}</div>
                  {sug.applied_changes && sug.applied_changes.applied && (
                    <div style={{ marginTop: '5px', padding: '5px', background: '#4CAF50', color: 'white', borderRadius: '3px', fontSize: '12px' }}>
                       Auto-applied successfully!
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
          <div className="suggestion-output-wrapper">
            {loading && (
              <div className="loader-overlay">
                <div className="loader-spinner-large"></div>
                <p className="loader-text">Fetching AI suggestion...</p>
              </div>
            )}
            <textarea
              className={`suggestion-output ${loading ? 'loading' : ''}`}
              value={suggestion}
              readOnly
              placeholder="Suggestion will appear here..."
            />
          </div>
          {suggestionData?.applied_changes && (
            <div style={{ marginTop: '10px', padding: '10px', background: suggestionData.applied_changes.applied ? '#d4edda' : '#f8d7da', borderRadius: '5px' }}>
              {suggestionData.applied_changes.applied ? (
                <div>
                  <strong> Auto-Applied:</strong> {suggestionData.applied_changes.message}
                </div>
              ) : (
                <div>
                  <strong> Auto-Apply Failed:</strong> {suggestionData.applied_changes.message}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {suggestionData && !loading && (
        <button
          className="confirm-button"
          onClick={handleConfirmSuggestion}
          disabled={confirming}
        >
          {confirming ? (
            <>
              <span className="spinner"></span>
              Adding to RAG...
            </>
          ) : (
            'Suggestion works'
          )}
        </button>
      )}
    </div>
  )
}

export default CustomSuggestion

