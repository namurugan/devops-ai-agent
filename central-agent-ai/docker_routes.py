"""
Docker Routes - AI suggestions for docker-deploy
Handles docker-deploy specific suggestion requests using error messages
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
import logging
import asyncio
import math
import os
import shutil
from concurrent.futures import ThreadPoolExecutor

from docker_ai_service import get_docker_ai_service
from rag_service import get_rag_service
from common_models import SuggestionRequest, ConfirmSuggestionRequest


def clean_nan_values(obj):
    """
    Recursively clean NaN, Infinity, and -Infinity values from a dictionary/list
    to make it JSON serializable.
    
    Replaces:
    - nan -> None (or can use 0.0)
    - inf -> None (or can use 0.0)
    - -inf -> None (or can use 0.0)
    """
    if isinstance(obj, dict):
        return {key: clean_nan_values(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [clean_nan_values(item) for item in obj]
    elif isinstance(obj, float):
        if math.isnan(obj):
            return None  # or 0.0 if you prefer
        elif math.isinf(obj):
            return None  # or 0.0 if you prefer
        else:
            return obj
    else:
        return obj
import sys
import os
# Add parent directory to path to import codeExecutor
# docker_routes.py is in central-agent-ai/, codeExecutor.py is in parent directory
try:
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    from codeExecutor import execute_hardcoded_logic
except ImportError as e:
    logger.warning(f"Failed to import codeExecutor: {e}. Hardcoded fixes will not work.")
    execute_hardcoded_logic = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/docker/suggestions", tags=["Docker Suggestions"])


def replace_file_from_working_code(source_file: str, target_file: str) -> dict:
    """
    Replace target file with source file from D:\WorkingCode\ directory.
    
    Args:
        source_file: Source file path (e.g., "D:\\WorkingCode\\docker-compose.yml")
        target_file: Target file path (e.g., "D:\\AgenticAI\\docker-deploy\\docker-compose.yml")
    
    Returns:
        dict: Result with status and message
    """
    try:
        if not os.path.exists(source_file):
            return {
                "success": False,
                "message": f"Source file not found: {source_file}"
            }
        
        # Create target directory if it doesn't exist
        target_dir = os.path.dirname(target_file)
        if not os.path.exists(target_dir):
            os.makedirs(target_dir)
            logger.info(f"Created target directory: {target_dir}")
        
        # Copy source file to target file
        shutil.copy2(source_file, target_file)
        logger.info(f"Successfully replaced {target_file} with {source_file}")
        return {
            "success": True,
            "message": f"Successfully replaced {target_file} with {source_file}"
        }
    except Exception as e:
        logger.error(f"Error replacing file: {e}")
        return {
            "success": False,
            "message": f"Error replacing file: {str(e)}"
        }


# In-memory storage for latest docker suggestion (for UI polling)
_latest_suggestion = None
_latest_suggestion_timestamp = None
_request_in_progress = False
_request_start_time = None


@router.post("/get")
async def get_suggestion(request: SuggestionRequest):
    """
    Get AI suggestion for docker-deploy errors from build response
    
    Workflow:
    1. Extracts error messages from build response
    2. If no errors → Returns "no_issues" status (don't call AI)
    3. If errors exist:
       - First checks RAG for similar errors
       - If found in RAG → Returns RAG suggestion
       - If not found → Uses Docker AI service to generate suggestion
    4. Returns suggestion with source (rag/ai)
    
    Input: Full build response from docker-deploy with errors array
    """
    try:
        # Declare all global variables at the top of the function
        global _request_in_progress, _request_start_time, _latest_suggestion, _latest_suggestion_timestamp
        
        # Mark request as in progress
        _request_in_progress = True
        _request_start_time = datetime.utcnow().isoformat()
        logger.info(f"NEW REQUEST STARTED - request_in_progress=True, request_start_time={_request_start_time}")
        print(f"DOCKER ROUTES: NEW REQUEST STARTED - request_in_progress=True, request_start_time={_request_start_time}")
        
        build_response = request.build_response
        
        # Extract errors and warnings from build response
        errors = build_response.get("errors", [])
        warnings = build_response.get("warnings", [])
        
        # Check if deployment was successful
        success = build_response.get("success", True)
        
        # Extract error message from build_response if present (even if errors array is empty)
        error_message_top_level = build_response.get("error", "").strip()
        
        # Check if there are any errors (only errors, warnings are ignored for AI)
        has_errors_in_array = len(errors) > 0
        has_error_field = bool(error_message_top_level)
        has_warnings = len(warnings) > 0
        
        # Consider it an error if:
        # 1. success is False, OR
        # 2. errors array has items, OR
        # 3. error field has content
        has_errors = not success or has_errors_in_array or has_error_field
        
        # Log what we detected
        logger.info(f"DOCKER-DEPLOY error detection:")
        logger.info(f"   success: {success}")
        logger.info(f"   has_errors_in_array: {has_errors_in_array} (count: {len(errors)})")
        logger.info(f"   has_error_field: {has_error_field} (length: {len(error_message_top_level) if error_message_top_level else 0})")
        logger.info(f"   has_errors: {has_errors}")
        print(f"DOCKER ROUTES: Error detection - success={success}, errors_array={has_errors_in_array}, error_field={has_error_field}, has_errors={has_errors}")
        
        # Only proceed if there are actual errors (warnings are ignored)
        if not has_errors:
            # No errors - don't call AI (warnings don't trigger AI)
            logger.info("No errors in docker-deploy response. Skipping AI call (warnings are ignored).")
            response_data = {
                "status": "no_issues",
                "message": "Docker deployment completed successfully with no errors or warnings. No AI suggestion needed.",
                "build_response": build_response,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Store latest suggestion for UI polling
            _latest_suggestion = response_data
            _latest_suggestion_timestamp = datetime.utcnow().isoformat()
            _request_in_progress = False  # Mark as completed
            _request_start_time = None  # CRITICAL: Reset so next request is detected as new
            
            return response_data
        
        # Get build_type from build_response
        build_type = build_response.get("build_type", "docker")
        
        # Docker-deploy: extract error messages
        # Priority: 1) errors array, 2) error field, 3) build_log if success is False
        error_messages = []
        
        # First, collect errors from errors array
        if has_errors_in_array:
            for err in errors:
                if isinstance(err, dict):
                    error_messages.append(err.get("message", str(err)))
                else:
                    error_messages.append(str(err))
        
        # Second, add error field if present (even if errors array has items, error field might have more context)
        if has_error_field:
            error_messages.append(error_message_top_level)
        
        # Third, if success is False and we still don't have error messages, extract from build_log
        if not success and not error_messages:
            build_log = build_response.get("build_log", "")
            if build_log and build_log.strip():
                # Extract error lines from build_log (lines with error keywords, not just any line)
                build_log_lines = build_log.split('\n')
                error_lines = []
                for line in build_log_lines:
                    line_lower = line.lower()
                    # Check for common error patterns (but exclude info/status lines)
                    if any(keyword in line_lower for keyword in [
                        'error', 'unable', 'failed', 'cannot', 'not found', 
                        'exception', 'timeout', 'refused', 'denied', 'failed to',
                        'cannot find the file specified', 'docker desktop'
                    ]) and 'level=warning' not in line_lower and 'level=info' not in line_lower:
                        error_lines.append(line.strip())
                
                if error_lines:
                    error_messages.append('\n'.join(error_lines))
                else:
                    # If no specific error lines found, use the last portion of build_log
                    # (usually contains the actual error at the end)
                    last_portion = build_log[-500:] if len(build_log) > 500 else build_log
                    error_messages.append(last_portion)
        
        # Combine all error messages (remove duplicates)
        if error_messages:
            # Remove duplicate messages (same content)
            unique_messages = []
            seen = set()
            for msg in error_messages:
                msg_stripped = msg.strip()
                if msg_stripped and msg_stripped not in seen:
                    seen.add(msg_stripped)
                    unique_messages.append(msg_stripped)
            error_message = "\n".join(unique_messages)
        else:
            # Fallback: use error field if available
            error_message = error_message_top_level if error_message_top_level else ""
        
        # Final fallback: if we still don't have an error message but success is False, use build_log
        if (not error_message or not error_message.strip()) and not success:
            build_log = build_response.get("build_log", "")
            if build_log and build_log.strip():
                # Extract error portion from build_log (last 500 chars usually contains error)
                error_message = build_log[-500:] if len(build_log) > 500 else build_log
        
        # Clean up error message (remove leading/trailing whitespace)
        error_message = error_message.strip() if error_message else ""
        
        # Print error message
        print("\n" + "=" * 80)
        print("DOCKER ROUTES (central-agent-ai) - ERROR MESSAGE")
        print("=" * 80)
        print(f"Error Message:\n{error_message if error_message else '(empty)'}")
        print("=" * 80 + "\n")
        
        if not error_message or not error_message.strip():
            # No errors to send - return no_issues
            logger.info("No error messages found for docker-deploy. Skipping AI call.")
            response_data = {
                "status": "no_issues",
                "message": "No errors found. No AI suggestion needed.",
                "build_response": build_response,
                "timestamp": datetime.utcnow().isoformat()
            }
            _latest_suggestion = response_data
            _latest_suggestion_timestamp = datetime.utcnow().isoformat()
            _request_in_progress = False
            _request_start_time = None  # CRITICAL: Reset so next request is detected as new
            return response_data
        
        logger.info(f"   DOCKER-DEPLOY: Extracted error messages from build_response")
        logger.info(f"   error_message length: {len(error_message)} characters")
        logger.info(f"   error_message preview: {error_message[:200]}...")
        
        # Truncate if too long - keep LAST part of error messages (most recent errors)
        if len(error_message) > 2000:
            error_message = error_message[-2000:]  # Keep last chars for error messages
            logger.info(f"  DOCKER-DEPLOY: Truncated error_message to last 2000 characters")
        
        rag_service = get_rag_service()
        
        # Step 1: Check RAG first (but still call AI for fresh suggestions)
        logger.info(f"Checking RAG for similar errors: {error_message[:100]}...")
        rag_matches = rag_service.search_similar_errors(error_message, limit=1)
        
        # Always call AI service for fresh suggestions (don't skip even if RAG match found)
        # This ensures we get JSON response with model_used, prompt_sent, raw_response populated
        
        # Step 2: Always use Docker AI service (LangChain + DevOpsDeepSeek) (ALWAYS call AI for fresh suggestions)
        logger.info("Generating AI suggestion using LangChain and DevOpsDeepSeek model...")
        logger.info(f" Sending to AI service - Length: {len(error_message)} chars")
        logger.info(f" Content preview: {error_message[:300]}...")
        
        # Docker-deploy: use docker AI service with error messages
        # This uses LangChain PromptTemplate to format prompt and expects JSON response
        docker_ai_service = get_docker_ai_service()
        logger.info(f" DOCKER-DEPLOY: Calling docker_ai_service.get_suggestion()")
        logger.info(f"   error_message length: {len(error_message)} characters")
        logger.info(f"   Using LangChain PromptTemplate for JSON output")
        
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            ai_result = await loop.run_in_executor(
                executor,
                lambda: docker_ai_service.get_suggestion(
                    error_message=error_message  # Error messages only
                )
            )
        
        # Get suggestion from AI result (already formatted with "### Response:" header and JSON)
        suggestion = ai_result.get("suggestion", "").strip()
        prompt_sent = ai_result.get("prompt_sent", "")
        
        # Debug: Check what we received from AI service
        logger.info(f"DOCKER ROUTES: Received AI result keys: {list(ai_result.keys())}")
        logger.info(f"DOCKER ROUTES: prompt_sent type: {type(prompt_sent)}, value: {prompt_sent[:100] if prompt_sent else 'None'}...")
        print(f"DOCKER ROUTES DEBUG: prompt_sent type={type(prompt_sent)}, length={len(prompt_sent) if prompt_sent else 0}")
        
        # Print prompt and suggestion from AI result (clearly visible in terminal)
        print("\n" + "=" * 100)
        print(" DOCKER ROUTES (central-agent-ai) - PROMPT SENT TO AI")
        print("=" * 100)
        if prompt_sent:
            print(prompt_sent)
        else:
            print(" WARNING: No prompt found in AI result!")
            print(f"AI result keys: {list(ai_result.keys())}")
            print(f"prompt_sent value: {prompt_sent}")
            print(f"prompt_sent type: {type(prompt_sent)}")
        print("=" * 100 + "\n")
        
        # Print RAW RESPONSE from AI (JSON string)
        raw_response_val = ai_result.get("raw_response", "")
        print("\n" + "=" * 100)
        print(" DOCKER ROUTES (central-agent-ai) - RAW RESPONSE FROM AI (JSON)")
        print("=" * 100)
        if raw_response_val:
            print(raw_response_val)
        else:
            print(" WARNING: No raw_response found in AI result!")
        print("=" * 100 + "\n")
        
        # Also log to logger
        logger.info("\n" + "=" * 100)
        logger.info(" DOCKER ROUTES (central-agent-ai) - PROMPT SENT TO AI")
        logger.info("=" * 100)
        if prompt_sent:
            prompt_lines = prompt_sent.split('\n')
            for line in prompt_lines:
                logger.info(line)
        else:
            logger.info("N/A - No prompt found in AI result")
        logger.info("=" * 100 + "\n")
        
        print("\n" + "=" * 80)
        print(" DOCKER ROUTES (central-agent-ai) - SUGGESTION")
        print("=" * 80)
        print(f"Suggestion:\n{suggestion}")
        print("=" * 80 + "\n")
        
        # Ensure all fields are properly set (no None values)
        model_used_val = ai_result.get("model_used", "")
        prompt_sent_val = ai_result.get("prompt_sent", "") or ""
        raw_response_val = ai_result.get("raw_response", "") or ""
        json_response_val = ai_result.get("json_response")
        
        # Debug: Print all values to ensure they're set
        logger.info(f"DOCKER ROUTES: Final response data:")
        logger.info(f"   model_used: '{model_used_val}' (type: {type(model_used_val)})")
        logger.info(f"   prompt_sent: '{prompt_sent_val[:100] if prompt_sent_val else 'EMPTY'}...' (length: {len(prompt_sent_val)})")
        logger.info(f"   raw_response: '{raw_response_val[:100] if raw_response_val else 'EMPTY'}...' (length: {len(raw_response_val)})")
        logger.info(f"   json_response: {type(json_response_val)} (None: {json_response_val is None})")
        
        # Clean NaN values from json_response to prevent JSON serialization errors
        if json_response_val:
            json_response_val = clean_nan_values(json_response_val)
        
        # Clean NaN values from build_response and rag_matches as well
        build_response_cleaned = clean_nan_values(build_response) if build_response else build_response
        rag_matches_cleaned = clean_nan_values(rag_matches) if rag_matches else rag_matches
        
        response_data = {
            "error_message": error_message,
            "suggestion": suggestion,
            "model_used": model_used_val,  # Ensure it's a string, not None
            "prompt_sent": prompt_sent_val,  # Ensure it's a string, not None
            "raw_response": raw_response_val,  # Ensure it's a string, not None
            "json_response": json_response_val,  # Include parsed JSON object (cleaned of NaN values)
            "source": "ai",
            "build_type": build_type,
            "build_response": build_response_cleaned,
            "rag_matches": rag_matches_cleaned,  # Include RAG matches even if not used
            "timestamp": datetime.utcnow().isoformat(),
            "message": "AI suggestion generated using LangChain and DevOpsDeepSeek model. If this works, confirm it to add to RAG storage."
        }
        
        # Store latest suggestion for UI polling
        _latest_suggestion = response_data
        _latest_suggestion_timestamp = datetime.utcnow().isoformat()
        _request_in_progress = False  # Mark as completed
        _request_start_time = None  # CRITICAL: Reset so next request is detected as new
        logger.info(f" Request completed - request_in_progress=False, request_start_time=None (reset for next request)")
        print(f" DOCKER ROUTES: Request completed - request_in_progress=False, request_start_time=None")
        
        return response_data
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        logger.error(f"Error getting suggestion: {e}")
        logger.error(f"Full traceback:\n{error_traceback}")
        print(f"\n{'='*80}")
        print(f" ERROR in docker_routes /get endpoint:")
        print(f"{'='*80}")
        print(f"Error: {e}")
        print(f"Type: {type(e).__name__}")
        print(f"\nFull traceback:\n{error_traceback}")
        print(f"{'='*80}\n")
        _request_in_progress = False
        _request_start_time = None  # CRITICAL: Reset on error too
        raise HTTPException(status_code=500, detail=f"Failed to get suggestion: {str(e)}\n\nTraceback:\n{error_traceback}")


@router.post("/confirm")
def confirm_suggestion(request: ConfirmSuggestionRequest):
    """
    Confirm that a docker suggestion worked and add it to RAG storage.
    Also applies hardcoded fixes if the suggestion contains keywords that trigger them.
    """
    try:
        rag_service = get_rag_service()
        
        # Combine error message and suggestion for hardcoded executor
        # The executor checks for keywords in the suggestion to trigger fixes
        llm_response_text = f"{request.error_message}\n{request.suggestion}"
        
        # Apply hardcoded fixes if the suggestion contains keywords
        hardcoded_result = {"executed": False, "message": "codeExecutor not available"}
        if execute_hardcoded_logic is not None:
            print(f"\n{'='*60}")
            print(f"DOCKER ROUTES: Checking for hardcoded fixes in suggestion")
            print(f"{'='*60}")
            try:
                hardcoded_result = execute_hardcoded_logic(
                    llm_response=llm_response_text,
                    fix_type="docker"  # Only apply docker-specific fixes
                )
                print(f"DOCKER ROUTES: Hardcoded fix result: {hardcoded_result}")
            except Exception as e:
                logger.error(f"Error executing hardcoded logic: {e}")
                import traceback
                logger.error(traceback.format_exc())
                hardcoded_result = {"executed": False, "message": f"Error: {str(e)}"}
        else:
            logger.warning("codeExecutor not available, skipping hardcoded fixes")
        
        # Replace file from D:\WorkingCode\ if suggestion works
        file_replace_result = None
        try:
            source_file = r"D:\WorkingCode\docker-compose.yml"
            target_file = r"D:\AgenticAI\docker-deploy\docker-compose.yml"
            file_replace_result = replace_file_from_working_code(source_file, target_file)
            if file_replace_result.get("success"):
                logger.info(f"  DOCKER: File replacement successful: {file_replace_result.get('message')}")
                print(f"  DOCKER ROUTES: File replacement successful: {file_replace_result.get('message')}")
            else:
                logger.warning(f"  DOCKER: File replacement failed: {file_replace_result.get('message')}")
                print(f"  DOCKER ROUTES: File replacement failed: {file_replace_result.get('message')}")
        except Exception as file_e:
            logger.error(f"  DOCKER: Error in file replacement: {file_e}")
            print(f"  DOCKER ROUTES: Error in file replacement: {file_e}")
            file_replace_result = {
                "success": False,
                "message": f"Error: {str(file_e)}"
            }
        
        success = rag_service.add_suggestion(
            error_message=request.error_message,
            suggestion=request.suggestion,
            build_type=request.build_type,
            model_used=request.model_used,
            prompt_sent=request.prompt_sent,
            raw_response=request.raw_response,
            source=request.source
        )
        
        if success:
            message = "Suggestion confirmed and added to RAG storage"
            if hardcoded_result.get("executed"):
                message += f". {hardcoded_result.get('message', 'Hardcoded fix applied')}"
            if file_replace_result and file_replace_result.get("success"):
                message += f". File replaced: {file_replace_result.get('message')}"
            
            response = {
                "status": "success",
                "message": message,
                "hardcoded_fix": hardcoded_result,
                "timestamp": datetime.utcnow().isoformat()
            }
            if file_replace_result:
                response["file_replacement"] = file_replace_result
            
            return response
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to add suggestion to RAG storage"
            )
            
    except Exception as e:
        logger.error(f"Error confirming suggestion: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to confirm suggestion: {str(e)}")


@router.get("/rag")
def get_rag_suggestions():
    """Get all confirmed suggestions from RAG storage"""
    try:
        rag_service = get_rag_service()
        suggestions = rag_service.get_all_suggestions()
        
        return {
            "count": len(suggestions),
            "suggestions": suggestions,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting RAG suggestions: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get RAG suggestions: {str(e)}")


@router.get("/latest")
def get_latest_suggestion():
    """Get the latest docker suggestion (for UI polling)"""
    global _latest_suggestion, _latest_suggestion_timestamp, _request_in_progress, _request_start_time
    
    # Debug logging for polling
    if _request_in_progress or _request_start_time:
        logger.info(f" /latest polled - in_progress: {_request_in_progress}, start_time: {_request_start_time}, has_suggestion: {_latest_suggestion is not None}")
        print(f" DOCKER ROUTES /latest polled - in_progress: {_request_in_progress}, start_time: {_request_start_time}")
    
    # Clean NaN values from _latest_suggestion before returning (safety measure)
    suggestion_cleaned = clean_nan_values(_latest_suggestion) if _latest_suggestion else None
    
    return {
        "has_suggestion": _latest_suggestion is not None,
        "suggestion": suggestion_cleaned,
        "timestamp": _latest_suggestion_timestamp,
        "request_in_progress": _request_in_progress,
        "request_start_time": _request_start_time,
        "current_time": datetime.utcnow().isoformat()
    }