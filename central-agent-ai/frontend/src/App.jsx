import { useState, useEffect, useRef } from 'react'
import { getSuggestion, confirmSuggestion, getLatestSuggestion, getLatestDockerSuggestion, confirmDockerSuggestion, getLatestAutomationSuggestion, confirmAutomationSuggestion } from './services/api'
import CustomSuggestion from './components/CustomSuggestion'
import './App.css'

function App() {
  const [currentPage, setCurrentPage] = useState('home') // 'home' or 'custom'
  const [suggestion, setSuggestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [suggestionData, setSuggestionData] = useState(null)
  const [confirming, setConfirming] = useState(false)
  const pollingIntervalRef = useRef(null)
  const lastTimestampRef = useRef(null)
  const lastRequestStartTimeRef = useRef({ build: null, docker: null, automation: null }) // Track request start times

  const handleGetSuggestion = async () => {
    // Set loading state and show loader immediately
    setLoading(true)
    setSuggestion('Fetching AI suggestion...')
    setSuggestionData(null)

    try {
      // Create a mock build response with an error for testing
      // In production, this would come from the build phase
      const buildResponse = {
        success: false,
        build_type: 'python',
        errors: [
          {
            message: 'SyntaxError: invalid syntax',
          },
        ],
        warnings: [],
        build_log: 'Error: SyntaxError: invalid syntax\n  File "main.py", line 10\n    print("Hello World"\n                        ^\nSyntaxError: invalid syntax',
        timestamp: new Date().toISOString(),
      }

      // Make POST call to /api/suggestions/get
      const response = await getSuggestion(buildResponse)

      // Once POST call returns 200, update suggestion
      if (response.status === 'no_issues') {
        setSuggestion('No errors or warnings found. Build completed successfully.')
        setSuggestionData(null)
      } else {
        // Display the suggestion in text box
        setSuggestion(response.suggestion || 'No suggestion available')
        setSuggestionData(response)
      }
    } catch (err) {
      setSuggestion(`Error: ${err.response?.data?.detail || err.message || 'Failed to get suggestion'}`)
      setSuggestionData(null)
      console.error('Error getting suggestion:', err)
    } finally {
      // Hide loader after API call completes
      setLoading(false)
    }
  }

  // Poll for latest suggestion to detect external API calls (both build and docker)
  useEffect(() => {
    const checkLatestSuggestion = async () => {
      try {
        // Check build, docker, and automation endpoints in parallel
        const [buildLatest, dockerLatest, automationLatest] = await Promise.all([
          getLatestSuggestion().catch(() => ({ request_in_progress: false, has_suggestion: false })),
          getLatestDockerSuggestion().catch(() => ({ request_in_progress: false, has_suggestion: false })),
          getLatestAutomationSuggestion().catch(() => ({ request_in_progress: false, has_suggestion: false }))
        ])
        
        // Debug logging for automation - always log to help debug
        console.log(' Automation suggestion status:', {
          has_suggestion: automationLatest.has_suggestion,
          request_in_progress: automationLatest.request_in_progress,
          timestamp: automationLatest.timestamp,
          suggestion: automationLatest.suggestion ? 'present' : 'missing',
          suggestion_type: typeof automationLatest.suggestion,
          suggestion_keys: automationLatest.suggestion ? Object.keys(automationLatest.suggestion) : 'none',
          suggestion_suggestion: automationLatest.suggestion?.suggestion ? 'has suggestion text' : 'no suggestion text',
          full_response: automationLatest
        })
        
        // Determine which requests are in progress.
        // Check suggestion availability first
        const dockerHasSuggestion = dockerLatest.has_suggestion && dockerLatest.suggestion && dockerLatest.timestamp
        const buildHasSuggestion = buildLatest.has_suggestion && buildLatest.suggestion && buildLatest.timestamp
        // CRITICAL FIX: More robust check for automation suggestion
        // Check if has_suggestion flag is true AND we have a suggestion object with content
        const automationHasSuggestion = automationLatest.has_suggestion === true && 
                                       automationLatest.suggestion !== null && 
                                       automationLatest.suggestion !== undefined &&
                                       automationLatest.timestamp &&
                                       (automationLatest.suggestion.suggestion || 
                                        automationLatest.suggestion.error_message ||
                                        automationLatest.suggestion.test_name)

        // For automation, only treat it as "in progress" if we don't yet have a suggestion
        const buildInProgress = !!buildLatest.request_in_progress
        const dockerInProgress = !!dockerLatest.request_in_progress
        const automationInProgress = !!automationLatest.request_in_progress && !automationHasSuggestion
        
        console.log(' Automation detection details:', {
          has_suggestion_flag: automationLatest.has_suggestion,
          has_suggestion_obj: !!automationLatest.suggestion,
          has_timestamp: !!automationLatest.timestamp,
          has_suggestion_text: !!(automationLatest.suggestion?.suggestion),
          has_error_message: !!(automationLatest.suggestion?.error_message),
          final_automationHasSuggestion: automationHasSuggestion,
          automationInProgress,
          request_in_progress_flag: automationLatest.request_in_progress
        })

        // Check if any request is in progress (with the automation safeguard above)
        const requestInProgress = buildInProgress || dockerInProgress || automationInProgress
        
        // CRITICAL FIX: Detect new requests by checking request_start_time
        // This catches requests even if request_in_progress flag isn't set yet
        const buildRequestStart = buildLatest.request_start_time
        const dockerRequestStart = dockerLatest.request_start_time
        const automationRequestStart = automationLatest.request_start_time
        
        // DEBUG: Log the raw values from backend
        console.log(' RAW BACKEND VALUES:', {
          build_request_in_progress: buildLatest.request_in_progress,
          build_request_start_time: buildRequestStart || 'null',
          docker_request_in_progress: dockerLatest.request_in_progress,
          docker_request_start_time: dockerRequestStart || 'null',
          automation_request_in_progress: automationLatest.request_in_progress,
          automation_request_start_time: automationRequestStart || 'null',
          calculated_requestInProgress: requestInProgress
        })
        
        // SIMPLIFIED LOGIC: Show loader whenever we detect ANY indication of an active request
        // The backend resets request_start_time to None after completion, so:
        // - If request_in_progress is true → request is active → show loader
        // - If request_start_time is not null → request exists → show loader (unless we have a suggestion)
        // - If request_start_time is null AND we had it tracked → request completed → reset tracking
        
        // CRITICAL: Check for new requests BEFORE updating tracking
        // A request is "new" if request_start_time exists and we tracked null (or nothing)
        const hasNewBuildRequest = buildRequestStart && 
                                   buildRequestStart !== null &&
                                   buildRequestStart !== undefined &&
                                   (!lastRequestStartTimeRef.current?.build || lastRequestStartTimeRef.current?.build === null)
        const hasNewDockerRequest = dockerRequestStart && 
                                    dockerRequestStart !== null &&
                                    dockerRequestStart !== undefined &&
                                    (!lastRequestStartTimeRef.current?.docker || lastRequestStartTimeRef.current?.docker === null)
        const hasNewAutomationRequest = automationRequestStart && 
                                        automationRequestStart !== null &&
                                        automationRequestStart !== undefined &&
                                        (!lastRequestStartTimeRef.current?.automation || lastRequestStartTimeRef.current?.automation === null)
        
        // Now update tracking AFTER checking for new requests
        // Reset tracking when request completes (request_start_time becomes null)
        if (!buildRequestStart && lastRequestStartTimeRef.current?.build) {
          lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, build: null }
          console.log(' Reset build request tracking - request completed')
        }
        if (!dockerRequestStart && lastRequestStartTimeRef.current?.docker) {
          lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, docker: null }
          console.log(' Reset docker request tracking - request completed')
        }
        if (!automationRequestStart && lastRequestStartTimeRef.current?.automation) {
          lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, automation: null }
          console.log(' Reset automation request tracking - request completed')
        }
        
        // Update tracking when we see a request_start_time (different from what we tracked)
        if (buildRequestStart && buildRequestStart !== lastRequestStartTimeRef.current?.build) {
          lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, build: buildRequestStart }
          console.log(' Updated build request tracking:', buildRequestStart)
        }
        if (dockerRequestStart && dockerRequestStart !== lastRequestStartTimeRef.current?.docker) {
          lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, docker: dockerRequestStart }
          console.log(' Updated docker request tracking:', dockerRequestStart)
        }
        if (automationRequestStart && automationRequestStart !== lastRequestStartTimeRef.current?.automation) {
          lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, automation: automationRequestStart }
          console.log(' Updated automation request tracking:', automationRequestStart)
        }
        
        // SIMPLEST POSSIBLE RULE: Show loader whenever ANY AI activity is detected
        // 1. If request_in_progress is true → show loader (backend says request is active)
        // 2. If we see a new request_start_time → show loader (new request detected)
        // Hide loader only when we have a suggestion AND request is not in progress
        
        // Use RAW request_in_progress values directly from backend (most reliable)
        const rawRequestInProgress = !!buildLatest.request_in_progress || 
                                    !!dockerLatest.request_in_progress || 
                                    !!automationLatest.request_in_progress
        
        // Show loader if ANY of these are true
        const shouldShowLoader = rawRequestInProgress ||  // Backend says request is in progress
                                requestInProgress ||      // Calculated value (backup)
                                hasNewBuildRequest ||      // New build request
                                hasNewDockerRequest ||     // New docker request
                                hasNewAutomationRequest    // New automation request
        
        // SIMPLE: Show loader if we should, hide only if we have suggestion and no active request
        if (shouldShowLoader) {
          setLoading(true)
          console.log(' LOADER: TRUE - AI activity detected', {
            rawRequestInProgress,
            requestInProgress,
            hasNewBuildRequest,
            hasNewDockerRequest,
            hasNewAutomationRequest,
            buildRequestStart: buildRequestStart || 'null',
            dockerRequestStart: dockerRequestStart || 'null',
            automationRequestStart: automationRequestStart || 'null'
          })
        } else {
          // Only hide if we have a suggestion AND no request is in progress
          const hasAnySuggestion = buildHasSuggestion || dockerHasSuggestion || automationHasSuggestion
          if (hasAnySuggestion && !rawRequestInProgress && !requestInProgress) {
            setLoading(false)
            console.log(' LOADER: FALSE - suggestion received, no active requests')
          }
        }
        
        // Show the most recent suggestion (compare timestamps from all three sources)
        let latest = null
        let latestTimestamp = null
        
        // Collect all suggestions with timestamps
        const suggestions = []
        if (dockerHasSuggestion) {
          suggestions.push({ data: dockerLatest, timestamp: new Date(dockerLatest.timestamp).getTime() })
        }
        if (buildHasSuggestion) {
          suggestions.push({ data: buildLatest, timestamp: new Date(buildLatest.timestamp).getTime() })
        }
        if (automationHasSuggestion) {
          suggestions.push({ data: automationLatest, timestamp: new Date(automationLatest.timestamp).getTime() })
        }
        
        // Find the most recent suggestion
        if (suggestions.length > 0) {
          const mostRecent = suggestions.reduce((prev, current) => 
            current.timestamp > prev.timestamp ? current : prev
          )
          latest = mostRecent.data
          latestTimestamp = mostRecent.data.timestamp
        }
        
        // If there's a new suggestion (different timestamp), update UI
        if (latest && latestTimestamp) {
          // Only update if this is a new suggestion (different timestamp)
          // Convert timestamp to string for comparison (handles both ISO strings and Date objects)
          const timestampStr = latestTimestamp.toString()
          const lastTimestampStr = lastTimestampRef.current ? lastTimestampRef.current.toString() : null
          
          if (timestampStr !== lastTimestampStr) {
            lastTimestampRef.current = timestampStr
            
            const suggestionResponse = latest.suggestion
            
            console.log(' Updating UI with suggestion:', {
              source: latest === automationLatest ? 'automation' : (latest === dockerLatest ? 'docker' : 'build'),
              hasSuggestion: !!suggestionResponse,
              hasStatus: suggestionResponse?.status !== undefined,
              hasSuggestionText: !!suggestionResponse?.suggestion,
              suggestionResponse_keys: suggestionResponse ? Object.keys(suggestionResponse) : 'none'
            })
            
            // Handle different response formats (build/docker have 'status', automation might not)
            if (suggestionResponse && suggestionResponse.status === 'no_issues') {
              setSuggestion('No errors or warnings found. Build completed successfully.')
              setSuggestionData(null)
              // Only hide loader if no request is in progress
              if (!rawRequestInProgress && !requestInProgress) {
                setLoading(false)
              }
            } else if (suggestionResponse) {
              // For automation, suggestionResponse is the full response_data object with test_name, error_type, etc.
              // For build/docker, suggestionResponse.suggestion contains the text
              const suggestionText = suggestionResponse.suggestion || suggestionResponse.error_message || 'No suggestion available'
              
              // CRITICAL: Only set if we have actual content
              if (suggestionText && suggestionText !== 'No suggestion available') {
                // Set suggestion text
                setSuggestion(suggestionText)
                
                // Set full suggestion data (includes test_name, error_type for automation)
                setSuggestionData(suggestionResponse)
                
                // Only hide loader if we have a complete suggestion AND no request is in progress
                // The loader state is managed above - don't override it here unless request is definitely done
                const stillProcessing = rawRequestInProgress || requestInProgress || 
                                       hasNewBuildRequest || hasNewDockerRequest || hasNewAutomationRequest
                
                if (!stillProcessing && suggestionText && suggestionText.trim().length > 10) {
                  // Request is done and we have a good suggestion - hide loader
                  setLoading(false)
                  // Reset tracked start time for this service when request completes
                  if (latest === buildLatest) {
                    lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, build: null }
                  } else if (latest === dockerLatest) {
                    lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, docker: null }
                  } else if (latest === automationLatest) {
                    lastRequestStartTimeRef.current = { ...lastRequestStartTimeRef.current, automation: null }
                  }
                  console.log(' Displaying suggestion - hiding loader (request done)')
                } else {
                  console.log('⏳ Keeping loader on - request still processing or suggestion incomplete')
                }
              } else {
                // Fallback if suggestion structure is unexpected
                console.warn(' Suggestion structure unexpected:', latest)
                setSuggestion('Suggestion received but format is unexpected')
                setSuggestionData(latest)
                setLoading(false)
              }
            }
          } else {
            // Same timestamp - only hide loader if we have suggestion AND no request in progress
            if (latest.suggestion && (latest.suggestion.suggestion || latest.suggestion.error_message)) {
              if (!rawRequestInProgress && !requestInProgress) {
                setLoading(false)
              }
            }
          }
        }
      } catch (err) {
        console.error('Error checking latest suggestion:', err)
        setLoading(false)
      }
    }

    // Poll every 200ms for very fast UI updates - ensures loader appears immediately when AI is called
    pollingIntervalRef.current = setInterval(checkLatestSuggestion, 200)
    
    // Initial check
    checkLatestSuggestion()

    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current)
      }
    }
  }, []) // Empty dependency array - only run once on mount

  const handleConfirmSuggestion = async () => {
    if (!suggestionData || !suggestion || loading) {
      // If no suggestion, trigger getting one
      if (!loading) {
        handleGetSuggestion()
      }
      return
    }

    setConfirming(true)

    try {
      const confirmData = {
        error_message: suggestionData.error_message || '',
        suggestion: suggestion,
        build_type: suggestionData.build_type || 'python',
        model_used: suggestionData.model_used || '',
        prompt_sent: suggestionData.prompt_sent || '',
        raw_response: suggestionData.raw_response || '',
        source: suggestionData.source || 'ai',
      }

      // Use appropriate endpoint based on build_type
      if (suggestionData.build_type === 'docker' || suggestionData.build_type === 'docker-deploy') {
        await confirmDockerSuggestion(confirmData)
      } else if (suggestionData.build_type === 'automation' || suggestionData.test_name) {
        await confirmAutomationSuggestion(confirmData)
      } else {
        await confirmSuggestion(confirmData)
      }
      
      setSuggestion('Suggestion added to RAG successfully!')
      setSuggestionData(null)
      lastTimestampRef.current = null // Reset to allow new suggestions
    } catch (err) {
      alert(err.response?.data?.detail || err.message || 'Failed to confirm suggestion')
      console.error('Error confirming suggestion:', err)
    } finally {
      setConfirming(false)
    }
  }

  if (currentPage === 'custom') {
    return <CustomSuggestion onBack={() => setCurrentPage('home')} />
  }

  return (
    <div className="app">
      <h1 className="title">Agentic AI Service</h1>
      
      <div className="button-group">
        <button
          className="get-ai-button"
          onClick={() => setCurrentPage('custom')}
        >
          Get AI Suggestion
        </button>
      </div>

      <div className="suggestion-box-container">
        <label className="suggestion-label">
          AI Suggestion:
          {suggestionData?.test_name && (
            <span className="suggestion-source-badge">Automation Test</span>
          )}
          {suggestionData?.build_type === 'docker' && (
            <span className="suggestion-source-badge">Docker</span>
          )}
          {!suggestionData?.test_name && suggestionData?.build_type !== 'docker' && (
            <span className="suggestion-source-badge">Build</span>
          )}
        </label>
        
        {/* Automation-specific info */}
        {suggestionData?.test_name && (
          <div className="automation-info">
            <div className="info-item">
              <strong>Test:</strong> {suggestionData.test_name}
            </div>
            {suggestionData.error_type && (
              <div className="info-item">
                <strong>Error Type:</strong> <span className="error-type">{suggestionData.error_type}</span>
              </div>
            )}
            {suggestionData.error_message && (
              <div className="info-item">
                <strong>Error:</strong> <span className="error-message">{suggestionData.error_message.substring(0, 200)}{suggestionData.error_message.length > 200 ? '...' : ''}</span>
              </div>
            )}
          </div>
        )}
        
        <div className="suggestion-box-wrapper">
          {loading && (
            <div className="loader-overlay">
              <div className="loader-spinner-large"></div>
              <p className="loader-text">Fetching AI suggestion...</p>
            </div>
          )}
          <textarea
            className={`suggestion-box ${loading ? 'loading' : ''}`}
            value={loading ? '' : suggestion}
            readOnly
            placeholder={loading ? 'Fetching AI suggestion...' : "Suggestion will appear here when build, docker, or automation errors are detected..."}
          />
        </div>
      </div>

      <button
        className="confirm-button"
        onClick={handleConfirmSuggestion}
        disabled={loading || confirming}
      >
        {loading ? (
          <>
            <span className="spinner"></span>
            Fetching AI suggestion...
          </>
        ) : confirming ? (
          <>
            <span className="spinner"></span>
            Adding to RAG...
          </>
        ) : (
          'Suggestion works'
        )}
      </button>
    </div>
  )
}

export default App

