"""
Automation Trigger Routes - Trigger automation tests and get suggestions
Handles triggering automation test runs and retrieving suggestions
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime, timedelta
import logging
import subprocess
import os
import sys
import signal
from typing import Dict, Any, Optional
from pydantic import BaseModel
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/automation", tags=["Automation"])


class TriggerAutomationRequest(BaseModel):
    """Request model for triggering automation tests"""
    test_path: Optional[str] = None  # Optional: specific test file or test name
    markers: Optional[str] = None  # Optional: pytest markers (e.g., "ui")
    verbose: bool = False  # Optional: verbose output


@router.post("/trigger")
def trigger_automation(request: Optional[TriggerAutomationRequest] = None):
    """
    Trigger automation tests by running pytest
    
    This endpoint runs pytest tests in the automation/tests directory.
    Tests will automatically send failures to the AI suggestion service.
    
    Args:
        request: Optional request body with test_path, markers, or verbose options
    
    Returns:
        dict: Test execution results including status, output, and any failures
    """
    try:
        logger.info("=" * 80)
        logger.info(" AUTOMATION TRIGGER - /trigger endpoint called")
        logger.info("=" * 80)
        
        # Get the automation tests directory path
        # Assuming we're in central-agent-ai/, go up one level to AgenticAI/, then to automation/tests
        current_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(current_dir)
        automation_tests_dir = os.path.join(parent_dir, "automation", "tests")
        
        if not os.path.exists(automation_tests_dir):
            raise HTTPException(
                status_code=404,
                detail=f"Automation tests directory not found: {automation_tests_dir}"
            )
        
        # Build pytest command
        pytest_cmd = [sys.executable, "-m", "pytest"]
        
        # Add test path if specified
        if request and request.test_path:
            test_path = request.test_path
            # If it's a relative path, make it relative to automation/tests
            if not os.path.isabs(test_path):
                test_path = os.path.join(automation_tests_dir, test_path)
            pytest_cmd.append(test_path)
        else:
            # Default: run all tests in automation/tests
            pytest_cmd.append(automation_tests_dir)
        
        # Add markers if specified
        if request and request.markers:
            pytest_cmd.extend(["-m", request.markers])
        
        # Add verbose flag if requested
        if request and request.verbose:
            pytest_cmd.append("-v")
        else:
            pytest_cmd.append("-v")  # Always use verbose for better output
        
        # Add JSON report for better parsing
        pytest_cmd.extend(["--tb=short", "--no-header"])
        
        logger.info(f"Running pytest command: {' '.join(pytest_cmd)}")
        logger.info(f"Working directory: {automation_tests_dir}")
        
        # Change to automation directory (where pytest.ini might be)
        automation_dir = os.path.join(parent_dir, "automation")
        original_cwd = os.getcwd()
        
        try:
            os.chdir(automation_dir)
            
            # Run pytest
            result = subprocess.run(
                pytest_cmd,
                capture_output=True,
                text=True,
                timeout=120,  # 2 minute timeout
                cwd=automation_dir
            )
            
            # Get output
            stdout = result.stdout
            stderr = result.stderr
            return_code = result.returncode
            
            logger.info(f"Pytest execution completed with return code: {return_code}")
            logger.info(f"Stdout length: {len(stdout)} characters")
            logger.info(f"Stderr length: {len(stderr)} characters")
            
            # Truncate very large outputs to prevent response size issues (keep last 500KB)
            MAX_OUTPUT_SIZE = 500 * 1024  # 500KB
            if len(stdout) > MAX_OUTPUT_SIZE:
                logger.warning(f"Stdout too large ({len(stdout)} chars), truncating to last {MAX_OUTPUT_SIZE} chars")
                stdout = "... [truncated] ...\n" + stdout[-MAX_OUTPUT_SIZE:]
            if len(stderr) > MAX_OUTPUT_SIZE:
                logger.warning(f"Stderr too large ({len(stderr)} chars), truncating to last {MAX_OUTPUT_SIZE} chars")
                stderr = "... [truncated] ...\n" + stderr[-MAX_OUTPUT_SIZE:]
            
            # Determine status
            if return_code == 0:
                status = "success"
                message = "All tests passed"
                ai_suggestion = None  # No need to call AI if tests passed
            elif return_code == 1:
                status = "failed"
                message = "Some tests failed"
                ai_suggestion = None  # Will be set below if AI call succeeds
            elif return_code == 2:
                status = "error"
                message = "Test execution error"
                ai_suggestion = None  # Will be set below if AI call succeeds
            elif return_code == 3:
                status = "interrupted"
                message = "Test execution interrupted"
                ai_suggestion = None
            elif return_code == 4:
                status = "usage_error"
                message = "Pytest usage error"
                ai_suggestion = None
            elif return_code == 5:
                status = "no_tests"
                message = "No tests collected"
                ai_suggestion = None
            else:
                status = "unknown"
                message = f"Unknown return code: {return_code}"
                ai_suggestion = None
            
            # If tests failed (return_code != 0), automatically call AI service
            if return_code != 0 and status in ["failed", "error"]:
                logger.info("=" * 80)
                logger.info(" AUTOMATION TRIGGER - Tests failed, checking for AI suggestion")
                logger.info("=" * 80)
                
                # First, check if conftest.py hooks already called the AI service
                # (they automatically call it when tests fail)
                try:
                    import automation_routes
                    existing_suggestion = automation_routes._latest_suggestion
                    existing_timestamp = automation_routes._latest_suggestion_timestamp
                    
                    if existing_suggestion and existing_timestamp:
                        # Check if the suggestion is recent (within last 5 minutes)
                        try:
                            suggestion_time = datetime.fromisoformat(existing_timestamp.replace('Z', '+00:00'))
                            time_diff = datetime.utcnow() - suggestion_time.replace(tzinfo=None)
                            
                            if time_diff < timedelta(minutes=5):
                                logger.info("Found recent AI suggestion from conftest.py hooks, using it")
                                logger.info(f"  Suggestion timestamp: {existing_timestamp}")
                                logger.info(f"  Age: {time_diff.total_seconds():.2f} seconds")
                                
                                ai_suggestion = {
                                    "build_type": "automation",
                                    "error_message": existing_suggestion.get("error_message", ""),
                                    "suggestion": existing_suggestion.get("suggestion", ""),
                                    "model_used": existing_suggestion.get("model_used", ""),
                                    "prompt_sent": existing_suggestion.get("prompt_sent", ""),
                                    "raw_response": existing_suggestion.get("raw_response", ""),
                                    "source": existing_suggestion.get("source", "ai"),
                                    "timestamp": existing_timestamp
                                }
                                
                                logger.info(f"Using existing AI suggestion (length: {len(ai_suggestion.get('suggestion', ''))})")
                                # Skip calling AI service again
                                ai_result = None
                            else:
                                logger.info(f"Existing suggestion is too old ({time_diff.total_seconds():.2f} seconds), will call AI service")
                                existing_suggestion = None
                        except Exception as time_check_e:
                            logger.warning(f"Could not check suggestion timestamp: {time_check_e}, will call AI service")
                            existing_suggestion = None
                    else:
                        logger.info("No existing AI suggestion found, will call AI service")
                        existing_suggestion = None
                        
                except Exception as check_e:
                    logger.warning(f"Could not check for existing suggestion: {check_e}, will call AI service")
                    existing_suggestion = None
                
                # Only call AI service if we don't have a recent suggestion
                if not existing_suggestion:
                    logger.info("=" * 80)
                    logger.info(" AUTOMATION TRIGGER - Calling AI service (no recent suggestion found)")
                    logger.info("=" * 80)
                    
                    try:
                        # Import automation AI service
                        from automation_ai_service import get_automation_ai_service
                        
                        # Prepare error message from pytest output
                        error_message = f"{stdout}\n{stderr}".strip()
                        if not error_message:
                            error_message = f"Test execution failed with return code {return_code}"
                        
                        # Prepare test log (combine stdout and stderr)
                        test_log = f"STDOUT:\n{stdout}\n\nSTDERR:\n{stderr}".strip()
                        
                        logger.info(f"Calling automation AI service with error message (length: {len(error_message)})")
                        
                        # Call AI service with timeout to prevent hanging
                        # Use ThreadPoolExecutor to add timeout capability
                        automation_ai_service = get_automation_ai_service()
                        
                        def call_ai_service():
                            return automation_ai_service.get_suggestion(
                                error_message=error_message,
                                test_log=test_log
                            )
                        
                        # Call with 5 minute timeout to prevent hanging
                        logger.info("=" * 80)
                        logger.info(" AUTOMATION TRIGGER - Starting AI service call")
                        logger.info(f"  Error message length: {len(error_message)}")
                        logger.info(f"  Test log length: {len(test_log) if test_log else 0}")
                        logger.info("=" * 80)
                        
                        try:
                            import time
                            ai_call_start = time.time()
                            logger.info(f"Submitting AI service call to ThreadPoolExecutor at {datetime.utcnow().isoformat()}")
                            
                            with ThreadPoolExecutor(max_workers=1) as executor:
                                future = executor.submit(call_ai_service)
                                logger.info("Waiting for AI service response (timeout: 300 seconds)...")
                                ai_result = future.result(timeout=300)  # 5 minute timeout
                                
                            ai_call_duration = time.time() - ai_call_start
                            logger.info("=" * 80)
                            logger.info(" AUTOMATION TRIGGER - AI service call completed")
                            logger.info(f"  Duration: {ai_call_duration:.2f} seconds")
                            logger.info(f"  Result keys: {list(ai_result.keys()) if isinstance(ai_result, dict) else 'Not a dict'}")
                            logger.info(f"  Has suggestion: {bool(ai_result.get('suggestion', '') if isinstance(ai_result, dict) else False)}")
                            if isinstance(ai_result, dict) and ai_result.get('suggestion'):
                                suggestion_preview = str(ai_result.get('suggestion', ''))[:200]
                                logger.info(f"  Suggestion preview: {suggestion_preview}...")
                            logger.info("=" * 80)
                            
                        except FutureTimeoutError:
                            logger.error("=" * 80)
                            logger.error(" AUTOMATION TRIGGER - AI service call timed out after 5 minutes")
                            logger.error("=" * 80)
                            ai_result = {
                                "suggestion": "AI service timed out. Please check test output manually.",
                                "model_used": "timeout",
                                "prompt_sent": "",
                                "raw_response": ""
                            }
                        except Exception as ai_call_e:
                            logger.error("=" * 80)
                            logger.error(f" AUTOMATION TRIGGER - Error calling AI service: {ai_call_e}")
                            import traceback
                            logger.error(traceback.format_exc())
                            logger.error("=" * 80)
                            ai_result = {
                                "suggestion": f"Error calling AI service: {str(ai_call_e)}",
                                "model_used": "error",
                                "prompt_sent": "",
                                "raw_response": ""
                            }
                        
                        # Extract AI suggestion response
                        logger.info("Building ai_suggestion dictionary...")
                        ai_suggestion = {
                            "build_type": "automation",
                            "error_message": error_message,
                            "suggestion": ai_result.get("suggestion", "") if isinstance(ai_result, dict) else str(ai_result),
                            "model_used": ai_result.get("model_used", "") if isinstance(ai_result, dict) else "unknown",
                            "prompt_sent": ai_result.get("prompt_sent", "") if isinstance(ai_result, dict) else "",
                            "raw_response": ai_result.get("raw_response", "") if isinstance(ai_result, dict) else "",
                            "source": "ai",
                            "timestamp": datetime.utcnow().isoformat()
                        }
                        
                        logger.info("=" * 80)
                        logger.info(" AUTOMATION TRIGGER - AI suggestion dictionary created")
                        logger.info(f"  Suggestion length: {len(ai_suggestion.get('suggestion', ''))}")
                        logger.info(f"  Model used: {ai_suggestion.get('model_used', 'N/A')}")
                        logger.info(f"  Has raw_response: {bool(ai_suggestion.get('raw_response', ''))}")
                        logger.info("=" * 80)
                        
                        # Also store in automation_routes for the /latest endpoint
                        try:
                            import automation_routes
                            automation_routes._latest_suggestion = {
                                "error_message": error_message,
                                "suggestion": ai_suggestion.get("suggestion", ""),
                                "model_used": ai_suggestion.get("model_used", ""),
                                "prompt_sent": ai_suggestion.get("prompt_sent", ""),
                                "raw_response": ai_suggestion.get("raw_response", ""),
                                "source": "ai",
                                "build_type": "automation",
                                "timestamp": datetime.utcnow().isoformat()
                            }
                            automation_routes._latest_suggestion_timestamp = datetime.utcnow().isoformat()
                            logger.info("AI suggestion stored in automation_routes for /latest endpoint")
                        except Exception as store_e:
                            logger.warning(f"Failed to store suggestion in automation_routes: {store_e}")
                    
                    except Exception as ai_e:
                        logger.error(f"Failed to get AI suggestion: {ai_e}")
                        import traceback
                        logger.error(traceback.format_exc())
                        ai_suggestion = {
                            "error": f"Failed to get AI suggestion: {str(ai_e)}",
                            "build_type": "automation",
                            "error_message": error_message if 'error_message' in locals() else "",
                            "source": "ai"
                        }
            
            # Build response
            logger.info("Building response object...")
            response = {
                "status": status,
                "message": message,
                "return_code": return_code,
                "stdout": stdout,
                "stderr": stderr,
                "command": " ".join(pytest_cmd),
                "working_directory": automation_dir,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Add AI suggestion if available
            if ai_suggestion:
                response["ai_suggestion"] = ai_suggestion
                logger.info(f"Added AI suggestion to response (has suggestion: {bool(ai_suggestion)})")
                logger.info(f"AI suggestion in response: {bool(response.get('ai_suggestion'))}")
                if response.get('ai_suggestion'):
                    ai_sugg = response['ai_suggestion']
                    logger.info(f"  - suggestion length: {len(ai_sugg.get('suggestion', ''))}")
                    logger.info(f"  - model_used: {ai_sugg.get('model_used', 'N/A')}")
            else:
                logger.warning("No AI suggestion to add to response (ai_suggestion is None or empty)")
            
            logger.info("=" * 80)
            logger.info(" AUTOMATION TRIGGER - Returning response")
            logger.info(f"  Status: {status}")
            logger.info(f"  Response keys: {list(response.keys())}")
            logger.info(f"  Has ai_suggestion: {bool(response.get('ai_suggestion'))}")
            if response.get('ai_suggestion'):
                logger.info(f"  AI suggestion keys: {list(response['ai_suggestion'].keys())}")
            logger.info("=" * 80)
            
            return response
            
        finally:
            # Restore original working directory
            os.chdir(original_cwd)
            
    except subprocess.TimeoutExpired:
        logger.error("Pytest execution timed out after 2 minutes")
        raise HTTPException(
            status_code=504,
            detail="Test execution timed out after 2 minutes"
        )
    except Exception as e:
        logger.error(f"Error triggering automation tests: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Failed to trigger automation tests: {str(e)}"
        )


@router.get("/suggestions")
def get_automation_suggestions():
    """
    Get the latest automation suggestion
    
    This endpoint retrieves the most recent automation test failure suggestion
    that was generated by the AI service.
    
    Returns:
        dict: Latest automation suggestion or null if no suggestion available
    """
    try:
        # Import automation_routes module to access the latest suggestion
        # This is safe because both modules are loaded in the same process
        import automation_routes
        
        _latest_suggestion = automation_routes._latest_suggestion
        _latest_suggestion_timestamp = automation_routes._latest_suggestion_timestamp
        
        logger.info(" AUTOMATION TRIGGER - /suggestions endpoint called")
        
        if _latest_suggestion is None:
            return {
                "has_suggestion": False,
                "suggestion": None,
                "timestamp": None,
                "message": "No automation suggestions available"
            }
        
        return {
            "has_suggestion": True,
            "suggestion": _latest_suggestion,
            "timestamp": _latest_suggestion_timestamp,
            "message": "Latest automation suggestion retrieved successfully"
        }
        
    except Exception as e:
        logger.error(f"Error getting automation suggestions: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get automation suggestions: {str(e)}"
        )
