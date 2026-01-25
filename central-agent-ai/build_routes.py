"""
Build Routes - AI suggestions for build-phase
Handles build-phase specific suggestion requests using build_log
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime
import logging
import asyncio
import os
import shutil
from concurrent.futures import ThreadPoolExecutor

from build_ai_service import get_build_ai_service
from rag_service import get_rag_service
from common_models import SuggestionRequest, ConfirmSuggestionRequest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import hardcoded executor (after logger is defined)
HARDCODED_EXECUTOR_AVAILABLE = False
try:
    import sys
    import os
    # Add parent directory to path to import codeExecutor
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    from codeExecutor import execute_hardcoded_logic
    HARDCODED_EXECUTOR_AVAILABLE = True
    logger.info("codeExecutor imported successfully")
except ImportError as e:
    logger.warning(f"codeExecutor not available: {e}")
    HARDCODED_EXECUTOR_AVAILABLE = False

router = APIRouter(prefix="/api/build/suggestions", tags=["Build Suggestions"])

# Backward compatibility router for old endpoint /api/suggestions/get
legacy_router = APIRouter(prefix="/api/suggestions", tags=["Legacy Suggestions"])


def replace_file_from_working_code(source_file: str, target_file: str) -> dict:
    """
    Replace target file with source file from D:\WorkingCode\ directory.
    
    Args:
        source_file: Source file path (e.g., "D:\\WorkingCode\\App.jsx")
        target_file: Target file path (e.g., "D:\\AgenticAI\\frontend\\src\\App.jsx")
    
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

# In-memory storage for latest build suggestion (for UI polling)
_latest_suggestion = None
_latest_suggestion_timestamp = None
_request_in_progress = False
_request_start_time = None


@router.post("/get")
async def get_suggestion(request: SuggestionRequest):
    """
    Get AI suggestion for build-phase errors from build response
    
    Workflow:
    1. Extracts build_log from build_response
    2. Sends build_log to AI service to get suggestion
    3. Returns suggestion
    
    Input: Full build response from build-phase with build_log
    """
    try:
        # Declare all global variables at the top of the function
        global _request_in_progress, _request_start_time, _latest_suggestion, _latest_suggestion_timestamp
        
        # Mark request as in progress
        _request_in_progress = True
        _request_start_time = datetime.utcnow().isoformat()
        logger.info(f"NEW REQUEST STARTED - request_in_progress=True, request_start_time={_request_start_time}")
        print(f"BUILD ROUTES: NEW REQUEST STARTED - request_in_progress=True, request_start_time={_request_start_time}")
        
        build_response = request.build_response
        
        # Debug: Print what we received
        print("\n" + "=" * 80)
        print("DEBUG - BUILD RESPONSE RECEIVED")
        print("=" * 80)
        print(f"build_response keys: {list(build_response.keys())}")
        print(f"build_response.get('build_log'): {repr(build_response.get('build_log', 'NOT FOUND'))}")
        print(f"build_response.get('errors'): {build_response.get('errors', [])}")
        print("=" * 80 + "\n")
        
        # Extract build_log from build response - MUST be from 'build_log' key, NOT from errors
        # Do NOT use error messages - only use build_log
        if "build_log" not in build_response:
            logger.error("ERROR: 'build_log' key not found in build_response!")
            logger.error(f"Available keys: {list(build_response.keys())}")
            raise HTTPException(
                status_code=400,
                detail="'build_log' key is required in build_response. Do not use error messages."
            )
        
        # Extract and clean build_log
        build_log = build_response.get("build_log", "").strip()
        build_type = build_response.get("build_type", "frontend")
        error_messages = build_response.get("errors", [])
        
        # Validate build_log exists and is not empty
        if not build_log:
            logger.error("ERROR: build_log is empty or None!")
            logger.error(f"build_log value: {repr(build_response.get('build_log'))}")
            raise HTTPException(
                status_code=400,
                detail="'build_log' must be a non-empty string. Do not use error messages."
            )
        
        logger.info(f"BUILD-PHASE: Extracted build_log and errors from build_response")
        logger.info(f"   build_log length: {len(build_log)} characters")
        logger.info(f"   error_messages count: {len(error_messages)}")
        logger.info(f"   build_type: {build_type}")
        
        # Print BUILD LOG and ERRORS being sent to AI
        print("\n" + "=" * 80)
        print(" BUILD ROUTES - SENDING BUILD LOG AND ERRORS TO AI")
        print("=" * 80)
        print(f"BUILD LOG (Sending to AI Service):")
        print("-" * 80)
        print(build_log[:500] + "..." if len(build_log) > 500 else build_log)
        print("-" * 80)
        if error_messages:
            print(f"ERROR MESSAGES (Sending to AI Service):")
            print("-" * 80)
            for err in error_messages[:5]:  # Show first 5 errors
                if isinstance(err, dict):
                    print(f"- {err.get('message', str(err))}")
                else:
                    print(f"- {str(err)}")
            if len(error_messages) > 5:
                print(f"... and {len(error_messages) - 5} more errors")
            print("-" * 80)
        print(f"Build Log Length: {len(build_log)} characters")
        print(f"Build Type: {build_type}")
        print("=" * 80 + "\n")
        
        # Call Build AI service with build_log and error_messages
        build_ai_service = get_build_ai_service()
        logger.info(f"BUILD-PHASE: Calling build_ai_service.get_suggestion()")
        
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            ai_result = await loop.run_in_executor(
                executor,
                lambda: build_ai_service.get_suggestion(
                    build_log=build_log,
                    build_type=build_type,
                    error_messages=error_messages
                )
            )
        
        response_data = {
            "error_message": build_log,
            "suggestion": ai_result.get("suggestion", ""),
            "model_used": ai_result.get("model_used", ""),
            "prompt_sent": ai_result.get("prompt_sent", ""),
            "raw_response": ai_result.get("raw_response", ""),
            "json_response": ai_result.get("json_response"),  # Parsed JSON object (optional)
            "source": "ai",
            "build_type": build_type,
            "build_response": build_response,
            "timestamp": datetime.utcnow().isoformat(),
            "message": "AI suggestion generated."
        }
        
        # Store latest suggestion for UI polling IMMEDIATELY (before returning)
        # This ensures UI can see the suggestion as soon as it's available
        _latest_suggestion = response_data
        _latest_suggestion_timestamp = datetime.utcnow().isoformat()
        _request_in_progress = False  # Mark as completed
        _request_start_time = None  # CRITICAL: Reset so next request is detected as new
        
        logger.info(f"Suggestion stored for UI polling. Timestamp: {_latest_suggestion_timestamp}")
        logger.info(f"Request completed - request_in_progress=False, request_start_time=None (reset for next request)")
        print(f"BUILD ROUTES: Request completed - request_in_progress=False, request_start_time=None")
        
        return response_data
        
    except Exception as e:
        logger.error(f"Error getting suggestion: {e}")
        _request_in_progress = False
        _request_start_time = None  # CRITICAL: Reset on error too
        raise HTTPException(status_code=500, detail=f"Failed to get suggestion: {str(e)}")


@router.post("/confirm")
def confirm_suggestion(request: ConfirmSuggestionRequest):
    """
    Confirm that a build suggestion worked and add it to RAG storage
    Also executes hardcoded logic if conditions are met
    """
    execution_result = None
    
    # Step 1: Execute hardcoded logic if available
    if HARDCODED_EXECUTOR_AVAILABLE:
        try:
            # Extract LLM response from request
            llm_response = request.suggestion or request.raw_response or request.error_message or ""
            logger.info(f" Executing hardcoded logic with LLM response (length: {len(llm_response)})")
            print(f" BUILD ROUTES: Executing hardcoded logic...")
            
            # Execute hardcoded logic for build fixes only (Fix #1, #2, #3: App.jsx related)
            # fix_type="build" ensures only Fix #1, #2, #3 run, not Fix #4 (which is for automation)
            execution_result = execute_hardcoded_logic(llm_response, fix_type="build")
            
            logger.info(f" Hardcoded executor result: {execution_result}")
            print(f" BUILD ROUTES: Hardcoded executor result: executed={execution_result.get('executed')}, message={execution_result.get('message')}")
        except Exception as e:
            logger.error(f"  Error in hardcoded executor: {e}")
            print(f"  BUILD ROUTES: Hardcoded executor error: {e}")
            # Don't fail the request if executor fails
            execution_result = {
                "executed": False,
                "message": f"Hardcoded executor error: {str(e)}",
                "file_path": None
            }
    else:
        logger.warning("Hardcoded executor not available, skipping code execution")
    
    # Step 2: Replace file from D:\WorkingCode\ if suggestion works
    file_replace_result = None
    try:
        source_file = r"D:\WorkingCode\App.jsx"
        target_file = r"D:\AgenticAI\frontend\src\App.jsx"
        source_file1 =r"D:\WorkingCode\main.py"
        target_file1 =r"D:\AgenticAI\backend\main.py"
        file_replace_result = replace_file_from_working_code(source_file, target_file)
        file_replace_result1 = replace_file_from_working_code(source_file1, target_file1)
        if file_replace_result.get("success"):
            logger.info(f"  BUILD: File replacement successful: {file_replace_result.get('message')}")
        else:
            logger.warning(f"  BUILD: File replacement failed: {file_replace_result.get('message')}")   
    except Exception as file_e:
        logger.error(f"  BUILD: Error in file replacement: {file_e}")
        file_replace_result = {
            "success": False,
            "message": f"Error: {str(file_e)}"
        }
    
    # Step 3: Add suggestion to RAG storage (non-blocking - don't fail if this errors)
    rag_success = False
    rag_error = None
    try:
        rag_service = get_rag_service()
        rag_success = rag_service.add_suggestion(
            error_message=request.error_message,
            suggestion=request.suggestion,
            build_type=request.build_type,
            model_used=request.model_used,
            prompt_sent=request.prompt_sent,
            raw_response=request.raw_response,
            source=request.source
        )
    except Exception as rag_e:
        logger.error(f"  Failed to add suggestion to RAG storage: {rag_e}")
        rag_error = str(rag_e)
        rag_success = False
    
    # Step 4: Build response
    if rag_success:
        response = {
            "status": "success",
            "message": "Suggestion confirmed and added to RAG storage",
            "timestamp": datetime.utcnow().isoformat()
        }
    else:
        # RAG failed, but return partial success if executor succeeded
        response = {
            "status": "partial_success",
            "message": "Hardcoded executor completed" + (f", but RAG storage failed: {rag_error}" if rag_error else ", but RAG storage failed"),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    # Add execution result if available
    if execution_result:
        response["execution_result"] = execution_result
        if execution_result.get("executed"):
            response["message"] = f"Code changes applied: {execution_result.get('message')}" + (
                f" (RAG storage failed: {rag_error})" if not rag_success and rag_error else ""
            )
    
    # Add file replacement result if available
    if file_replace_result:
        response["file_replacement"] = file_replace_result
        if file_replace_result.get("success"):
            response["message"] = response.get("message", "") + f" File replaced: {file_replace_result.get('message')}"
    
    return response


@router.get("/latest")
def get_latest_suggestion():
    """Get the latest build suggestion (for UI polling)"""
    global _latest_suggestion, _latest_suggestion_timestamp, _request_in_progress, _request_start_time
    
    # Debug logging for polling
    if _request_in_progress or _request_start_time:
        logger.info(f" /latest polled - in_progress: {_request_in_progress}, start_time: {_request_start_time}, has_suggestion: {_latest_suggestion is not None}")
        print(f" BUILD ROUTES /latest polled - in_progress: {_request_in_progress}, start_time: {_request_start_time}")
    
    return {
        "has_suggestion": _latest_suggestion is not None,
        "suggestion": _latest_suggestion,
        "timestamp": _latest_suggestion_timestamp,
        "request_in_progress": _request_in_progress,
        "request_start_time": _request_start_time,
        "current_time": datetime.utcnow().isoformat()
    }


# Backward compatibility endpoints for old /api/suggestions/* paths
@legacy_router.post("/get")
async def legacy_get_suggestion(request: SuggestionRequest):
    """
    Legacy endpoint: /api/suggestions/get
    Forwards to build suggestion handler for backward compatibility
    """
    logger.info("  Legacy endpoint /api/suggestions/get called. Redirecting to build handler.")
    return await get_suggestion(request)


@legacy_router.get("/latest")
def legacy_get_latest_suggestion():
    """
    Legacy endpoint: /api/suggestions/latest
    Forwards to build latest suggestion handler for backward compatibility
    """
    logger.info("  Legacy endpoint /api/suggestions/latest called. Redirecting to build handler.")
    return get_latest_suggestion()