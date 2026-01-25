"""
Automation Routes - AI suggestions for automation test errors
Handles automation-phase specific suggestion requests using test error logs
"""

from fastapi import APIRouter, HTTPException, Body
from datetime import datetime
import logging
import asyncio
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, Optional, List
from pydantic import BaseModel

from automation_ai_service import get_automation_ai_service
from rag_service import get_rag_service
from common_models import ConfirmSuggestionRequest

# Import hardcoded executor for automation fixes
try:
    import sys
    import os
    # Add parent directory to path to import codeExecutor
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    from codeExecutor import execute_hardcoded_logic
    HARDCODED_EXECUTOR_AVAILABLE = True
except ImportError as e:
    HARDCODED_EXECUTOR_AVAILABLE = False
    execute_hardcoded_logic = None
    # Logger not yet initialized, will log later if needed

# Configure logging to ensure messages are visible in terminal
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    force=True  # Force reconfiguration if already configured
)
logger = logging.getLogger(__name__)
# Ensure logger level is set
logger.setLevel(logging.INFO)

router = APIRouter(prefix="/api/automation/suggestions", tags=["Automation Suggestions"])


def replace_file_from_working_code(source_file: str, target_file: str) -> dict:
    """
    Replace target file with source file from D:\WorkingCode\ directory.
    
    Args:
        source_file: Source file path (e.g., "D:\\WorkingCode\\test_tasks_ui.py")
        target_file: Target file path (e.g., "D:\\AgenticAI\\automation\\tests\\test_tasks_ui.py")
    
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


# In-memory storage for latest automation suggestion (for UI polling)
_latest_suggestion = None
_latest_suggestion_timestamp = None
_request_in_progress = False
_request_start_time = None


class AutomationSuggestionRequest(BaseModel):
    """Request model for automation suggestions"""
    error_message: str
    test_log: Optional[str] = None
    test_name: Optional[str] = None
    error_type: Optional[str] = None
    stack_trace: Optional[str] = None
    error_messages: Optional[List] = None
    automation_response: Optional[Dict[str, Any]] = None
    
    class Config:
        # Allow extra fields for backward compatibility
        extra = "allow"


@router.post("/get")
async def get_suggestion(request: Dict[str, Any] = Body(...)):
    """
    Get AI suggestion for automation test errors
    
    Workflow:
    1. Extracts error information from automation_response or direct fields
    2. Sends error details to AI service to get suggestion
    3. Returns suggestion
    
    Input: Automation test error response or error details
    """
    # Force output to stdout immediately
    import sys
    sys.stdout.write("\n" + "=" * 80 + "\n")
    sys.stdout.write(" AUTOMATION ROUTES - /get endpoint called\n")
    sys.stdout.write("=" * 80 + "\n")
    sys.stdout.flush()
    
    try:
        logger.info("=" * 80)
        logger.info(" AUTOMATION ROUTES - /get endpoint called")
        logger.info("=" * 80)
        
        # Declare all global variables at the top of the function
        global _request_in_progress, _request_start_time, _latest_suggestion, _latest_suggestion_timestamp
        
        # Mark request as in progress
        _request_in_progress = True
        _request_start_time = datetime.utcnow().isoformat()
        
        logger.info(f" NEW REQUEST STARTED - request_in_progress=True, request_start_time={_request_start_time}")
        print(f" AUTOMATION ROUTES: NEW REQUEST STARTED - request_in_progress=True, request_start_time={_request_start_time}")
        
        # Handle both Pydantic model and dict
        if hasattr(request, 'dict'):
            request_dict = request.dict()
        elif hasattr(request, 'model_dump'):
            request_dict = request.model_dump()
        else:
            request_dict = request if isinstance(request, dict) else {}
        
        # Debug: Print what we received FIRST
        print("\n" + "=" * 80)
        print(" DEBUG - AUTOMATION ERROR RECEIVED")
        print("=" * 80)
        print(f"Request type: {type(request)}")
        print(f"Request dict type: {type(request_dict)}")
        print(f"Request dict keys: {list(request_dict.keys()) if isinstance(request_dict, dict) else 'Not a dict'}")
        print(f"Full request: {request_dict}")
        print("=" * 80 + "\n")
        
        # Extract error information from request
        # Support both direct fields and automation_response structure
        automation_response = request_dict.get("automation_response", {}) if isinstance(request_dict, dict) else {}
        
        # Extract error_message (required) - from direct field first, then automation_response
        error_message = None
        if isinstance(request_dict, dict):
            error_message = request_dict.get("error_message")
            if not error_message and isinstance(automation_response, dict):
                error_message = automation_response.get("error_message")
            if not error_message:
                error_message = request_dict.get("error")
            if not error_message and isinstance(automation_response, dict):
                error_message = automation_response.get("error")
        
        print(f" Extracted error_message: {repr(error_message)}")
        print(f"   error_message type: {type(error_message)}")
        print(f"   error_message is None: {error_message is None}")
        print(f"   error_message is empty string: {error_message == ''}")
        
        # Validate error_message exists
        if not error_message:
            logger.error(" ERROR: 'error_message' is required!")
            logger.error(f"Available keys: {list(request_dict.keys())}")
            raise HTTPException(
                status_code=400,
                detail="'error_message' is required. Provide the main error message from the test failure."
            )
        
        # Extract and clean error_message
        error_message = str(error_message).strip()
        
        # Extract optional fields
        test_log = None
        test_name = None
        error_type = None
        stack_trace = None
        error_messages = []
        
        if isinstance(request_dict, dict):
            test_log = request_dict.get("test_log")
            test_name = request_dict.get("test_name")
            error_type = request_dict.get("error_type")
            stack_trace = request_dict.get("stack_trace")
            error_messages = request_dict.get("error_messages", [])
            
            if isinstance(automation_response, dict):
                test_log = test_log or automation_response.get("test_log")
                test_name = test_name or automation_response.get("test_name")
                error_type = error_type or automation_response.get("error_type")
                stack_trace = stack_trace or automation_response.get("stack_trace")
                error_messages = error_messages or automation_response.get("error_messages", [])
        
        # Validate error_message exists and is not empty
        if not error_message:
            logger.error(" ERROR: error_message is empty or None!")
            raise HTTPException(
                status_code=400,
                detail="'error_message' must be a non-empty string."
            )
        
        logger.info(f" AUTOMATION-PHASE: Extracted error information")
        logger.info(f"   error_message length: {len(error_message)} characters")
        logger.info(f"   test_name: {test_name or 'N/A'}")
        logger.info(f"   error_type: {error_type or 'N/A'}")
        logger.info(f"   test_log length: {len(test_log) if test_log else 0} characters")
        logger.info(f"   error_messages count: {len(error_messages)}")
        
        # Log ERROR INFORMATION being sent to AI
        logger.info("\n" + "=" * 80)
        logger.info(" AUTOMATION ROUTES - SENDING ERROR TO AI")
        logger.info("=" * 80)
        logger.info(f" ERROR MESSAGE (Sending to AI Service):")
        logger.info("-" * 80)
        logger.info(error_message[:500] + "..." if len(error_message) > 500 else error_message)
        logger.info("-" * 80)
        if test_name:
            logger.info(f" TEST NAME: {test_name}")
        if error_type:
            logger.info(f" ERROR TYPE: {error_type}")
        if stack_trace:
            logger.info(f" STACK TRACE (Sending to AI Service):")
            logger.info("-" * 80)
            logger.info(stack_trace[:500] + "..." if len(stack_trace) > 500 else stack_trace)
            logger.info("-" * 80)
        if test_log:
            logger.info(f" TEST LOG (Sending to AI Service):")
            logger.info("-" * 80)
            logger.info(test_log[:500] + "..." if len(test_log) > 500 else test_log)
            logger.info("-" * 80)
        if error_messages:
            logger.info(f" ERROR MESSAGES (Sending to AI Service):")
            logger.info("-" * 80)
            for err in error_messages[:5]:  # Show first 5 errors
                if isinstance(err, dict):
                    logger.info(f"- {err.get('message', str(err))}")
                else:
                    logger.info(f"- {str(err)}")
            if len(error_messages) > 5:
                logger.info(f"... and {len(error_messages) - 5} more errors")
            logger.info("-" * 80)
        logger.info("=" * 80 + "\n")
        
        # Also print to console for immediate visibility
        print("\n" + "=" * 80)
        print(" AUTOMATION ROUTES - SENDING ERROR TO AI")
        print("=" * 80)
        print(f" ERROR MESSAGE (Sending to AI Service):")
        print("-" * 80)
        print(error_message[:500] + "..." if len(error_message) > 500 else error_message)
        print("-" * 80)
        if test_name:
            print(f" TEST NAME: {test_name}")
        if error_type:
            print(f" ERROR TYPE: {error_type}")
        if stack_trace:
            print(f" STACK TRACE (Sending to AI Service):")
            print("-" * 80)
            print(stack_trace[:500] + "..." if len(stack_trace) > 500 else stack_trace)
            print("-" * 80)
        if test_log:
            print(f" TEST LOG (Sending to AI Service):")
            print("-" * 80)
            print(test_log[:500] + "..." if len(test_log) > 500 else test_log)
            print("-" * 80)
        if error_messages:
            print(f" ERROR MESSAGES (Sending to AI Service):")
            print("-" * 80)
            for err in error_messages[:5]:  # Show first 5 errors
                if isinstance(err, dict):
                    print(f"- {err.get('message', str(err))}")
                else:
                    print(f"- {str(err)}")
            if len(error_messages) > 5:
                print(f"... and {len(error_messages) - 5} more errors")
            print("-" * 80)
        print("=" * 80 + "\n")
        
        # Call Automation AI service with error information
        automation_ai_service = get_automation_ai_service()
        logger.info(f" AUTOMATION-PHASE: Calling automation_ai_service.get_suggestion()")
        
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            ai_result = await loop.run_in_executor(
                executor,
                lambda: automation_ai_service.get_suggestion(
                    error_message=error_message,
                    test_log=test_log,
                    test_name=test_name,
                    error_type=error_type,
                    stack_trace=stack_trace,
                    error_messages=error_messages
                )
            )
        
        response_data = {
            "error_message": error_message,
            "suggestion": ai_result.get("suggestion", ""),
            "model_used": ai_result.get("model_used", ""),
            "prompt_sent": ai_result.get("prompt_sent", ""),
            "raw_response": ai_result.get("raw_response", ""),
            "json_response": ai_result.get("json_response"),  # Parsed JSON object (optional)
            "source": "ai",
            "test_name": test_name,
            "error_type": error_type,
            "automation_response": automation_response if automation_response else request_dict,
            "timestamp": datetime.utcnow().isoformat(),
            "message": "AI suggestion generated for automation error."
        }
        
        # Store latest suggestion for UI polling IMMEDIATELY (before returning)
        # This ensures UI can see the suggestion as soon as it's available
        _latest_suggestion = response_data
        _latest_suggestion_timestamp = datetime.utcnow().isoformat()
        _request_in_progress = False  # Mark as completed
        _request_start_time = None  # CRITICAL: Reset so next request is detected as new
        
        logger.info(f" Suggestion stored for UI polling. Timestamp: {_latest_suggestion_timestamp}")
        logger.info(f" Request start time reset to None - ready for next request")
        print(f" AUTOMATION ROUTES: Suggestion stored for UI polling. Timestamp: {_latest_suggestion_timestamp}")
        print(f" AUTOMATION ROUTES: Request start time reset to None")
        
        return response_data
        
    except HTTPException as http_ex:
        # Re-raise HTTP exceptions (validation errors, etc.)
        _request_in_progress = False
        _request_start_time = None  # CRITICAL: Reset on error
        logger.error(f" HTTP Exception in automation routes: {http_ex.detail}")
        print(f" AUTOMATION ROUTES: HTTP Exception - {http_ex.detail}")
        raise
    except Exception as e:
        # Ensure request_in_progress is reset on any error
        _request_in_progress = False
        _request_start_time = None  # CRITICAL: Reset on error
        logger.error(f" ERROR in automation routes: {e}")
        logger.error(f"   Error type: {type(e).__name__}")
        import traceback
        logger.error(f"   Traceback: {traceback.format_exc()}")
        print(f"\n EXCEPTION in automation routes:")
        print(f"   Error: {str(e)}")
        print(f"   Type: {type(e).__name__}")
        traceback.print_exc()
        print(f" AUTOMATION ROUTES: Request marked as NOT in progress due to error")
        raise HTTPException(status_code=500, detail=f"Failed to get suggestion: {str(e)}")


@router.post("/confirm")
def confirm_suggestion(request: ConfirmSuggestionRequest):
    """
    Confirm that an automation suggestion worked and add it to RAG storage
    Also executes hardcoded logic for automation-related fixes (Fix #4: Create Taskss typo)
    """
    try:
        execution_result = None
        
        # Step 1: Execute hardcoded logic for automation fixes (Fix #4)
        if HARDCODED_EXECUTOR_AVAILABLE:
            try:
                # Extract LLM response from request - combine all fields to ensure we capture all keywords
                llm_response_parts = []
                if request.suggestion:
                    llm_response_parts.append(str(request.suggestion))
                if request.raw_response:
                    llm_response_parts.append(str(request.raw_response))
                if request.error_message:
                    llm_response_parts.append(str(request.error_message))
                llm_response = " ".join(llm_response_parts) if llm_response_parts else ""
                
                logger.info(f" AUTOMATION: Executing hardcoded logic with LLM response (length: {len(llm_response)})")
                print(f" AUTOMATION ROUTES: Executing hardcoded logic for automation fixes...")
                print(f"   LLM response preview: {llm_response[:300]}...")
                
                # Execute hardcoded logic for automation fixes only (Fix #4: Create Taskss typo)
                # fix_type="automation" ensures only Fix #4 runs, not Fix #1, #2, #3 (which are for build/App.jsx)
                execution_result = execute_hardcoded_logic(llm_response, fix_type="automation")
                
                logger.info(f" AUTOMATION: Hardcoded executor result: {execution_result}")
                print(f" AUTOMATION ROUTES: Hardcoded executor result: executed={execution_result.get('executed')}, message={execution_result.get('message')}")
            except Exception as e:
                logger.error(f"  AUTOMATION: Error in hardcoded executor: {e}")
                print(f"  AUTOMATION ROUTES: Hardcoded executor error: {e}")
                # Don't fail the request if executor fails
                execution_result = {
                    "executed": False,
                    "message": f"Hardcoded executor error: {str(e)}",
                    "file_path": None
                }
        else:
            logger.warning("  AUTOMATION: Hardcoded executor not available, skipping code execution")
        
        # Step 2: Replace file from D:\WorkingCode\ if suggestion works
        file_replace_result = None
        try:
            source_file = r"D:\WorkingCode\test_tasks_ui.py"
            target_file = r"D:\AgenticAI\automation\tests\test_tasks_ui.py"
            file_replace_result = replace_file_from_working_code(source_file, target_file)
            if file_replace_result.get("success"):
                logger.info(f"  AUTOMATION: File replacement successful: {file_replace_result.get('message')}")
                print(f"  AUTOMATION ROUTES: File replacement successful: {file_replace_result.get('message')}")
            else:
                logger.warning(f"  AUTOMATION: File replacement failed: {file_replace_result.get('message')}")
                print(f"  AUTOMATION ROUTES: File replacement failed: {file_replace_result.get('message')}")
        except Exception as file_e:
            logger.error(f"  AUTOMATION: Error in file replacement: {file_e}")
            print(f"  AUTOMATION ROUTES: Error in file replacement: {file_e}")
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
                build_type=request.build_type or "automation",  # Use "automation" as default
                model_used=request.model_used,
                prompt_sent=request.prompt_sent,
                raw_response=request.raw_response,
                source=request.source
            )
        except Exception as rag_e:
            logger.error(f"  AUTOMATION: Failed to add suggestion to RAG storage: {rag_e}")
            rag_error = str(rag_e)
            rag_success = False
        
        # Build response
        if rag_success:
            message = "Suggestion confirmed and added to RAG storage"
            if file_replace_result and file_replace_result.get("success"):
                message += f". File replaced: {file_replace_result.get('message')}"
            
            response = {
                "status": "success",
                "message": message,
                "timestamp": datetime.utcnow().isoformat()
            }
            if file_replace_result:
                response["file_replacement"] = file_replace_result
        else:
            response = {
                "status": "partial_success",
                "message": "Hardcoded executor completed" + (f", but RAG storage failed: {rag_error}" if rag_error else ", but RAG storage failed"),
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Include execution result if available
        if execution_result:
            response["execution_result"] = execution_result
            if execution_result.get("executed"):
                response["message"] = f"Code changes applied: {execution_result.get('message')}" + (
                    f" (RAG storage failed: {rag_error})" if not rag_success and rag_error else ""
                )
        
        return response
    except Exception as e:
        logger.error(f"Error confirming automation suggestion: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Failed to confirm suggestion: {str(e)}")


@router.get("/latest")
def get_latest_suggestion():
    """Get the latest automation suggestion (for UI polling)"""
    global _latest_suggestion, _latest_suggestion_timestamp, _request_in_progress, _request_start_time
    
    # Debug logging for polling
    if _request_in_progress or _request_start_time or _latest_suggestion:
        logger.info(f" /latest polled - in_progress: {_request_in_progress}, start_time: {_request_start_time}, has_suggestion: {_latest_suggestion is not None}")
        print(f" AUTOMATION ROUTES /latest polled - in_progress: {_request_in_progress}, start_time: {_request_start_time}")
    
    return {
        "has_suggestion": _latest_suggestion is not None,
        "suggestion": _latest_suggestion,
        "timestamp": _latest_suggestion_timestamp,
        "request_in_progress": _request_in_progress,
        "request_start_time": _request_start_time,
        "current_time": datetime.utcnow().isoformat()
    }


@router.get("/test")
def test_endpoint():
    """Test endpoint to verify automation routes are working"""
    return {
        "status": "ok",
        "message": "Automation routes are working",
        "timestamp": datetime.utcnow().isoformat()
    }

