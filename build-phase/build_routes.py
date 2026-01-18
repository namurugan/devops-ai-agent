"""
Build Routes - Build Only
API1: Health Check
API2: Build (uses API1 response)
Returns errors/warnings - send to agentic-ai for suggestions
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
import logging
import httpx

from build_executor import BuildExecutor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/build", tags=["Build Phase APIs"])


# ============================================================================
# API1: Health Check
# ============================================================================

@router.get(
    "/health",
    summary="API1: Health Check",
    description="""
    **API1: Health Check**
    
    Returns system health status and AI model information.
    
    **Use Case:**
    - Check if the service is running
    - Get system status before building
    
    **Response:**
    - `status`: System health status (healthy/unhealthy)
    - `message`: Instructions for next steps
    
    **Next Step:** Use this response as input for API2 (build).
    """,
    response_description="System health status with AI model information"
)
def api1_health_check():
    """
    API1: Health Check
    
    Returns system health status. Use this response as input for API2 (build).
    """
    try:
        return {
            "status": "healthy",
            "service": "build-phase",
            "timestamp": datetime.utcnow().isoformat(),
            "message": "System is ready. Use this response as input for API2 (build). Send errors/warnings to agentic-ai for suggestions."
        }
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


# ============================================================================
# API2: Build
# ============================================================================

class BuildRequest(BaseModel):
    """Request model for API2: Build"""
    project_path: str = Field(
        default="..",
        description="Path to the project root directory (relative or absolute)"
    )
    build_type: str = Field(
        default="frontend",
        description="Type of build: 'frontend', 'backend', or 'both'",
        example="frontend"
    )
    build_command: Optional[str] = Field(
        default=None,
        description="Custom build command (optional, uses default if not provided)",
        example="npm run build"
    )
    health_check_response: Optional[Dict] = Field(
        default=None,
        description="Response from API1 (health check) - optional but recommended",
        example={
            "status": "healthy",
            "service": "build-phase",
            "ai_model": {"name": "deepseek-ai/deepseek-coder-1.3b-instruct", "loaded": True}
        }
    )
    
    class Config:
        schema_extra = {
            "example": {
                "project_path": "..",
                "build_type": "frontend",
                "build_command": "npm run build",
                "health_check_response": {
                    "status": "healthy",
                    "service": "build-phase"
                }
            }
        }


@router.post(
    "/build",
    summary="API2: Build Project",
    description="""
    **API2: Build Project**
    
    Builds frontend and/or backend projects into deployable format.
    
    **Input:**
    - Uses API1 health check response as input (optional but recommended)
    - `project_path`: Path to project root
    - `build_type`: Type of build (frontend/backend/both)
    - `build_command`: Custom build command (optional)
    
    **Output:**
    - `success`: Whether build succeeded
    - `build_log`: Full build log output
    - `errors`: Array of detected errors
    - `warnings`: Array of detected warnings
    - `artifacts`: List of generated build artifacts
    - `fix_suggestions`: AI-powered suggestions (automatically added if errors occur)
    
    **Workflow:**
    1. Executes build command
    2. Captures output and errors
    3. Returns build result with errors and build_log
    4. To get AI suggestions, manually call /api/build/suggestion endpoint with this response
    """,
    response_description="Build result with errors, warnings, and artifacts"
)
async def api2_build(request: BuildRequest):
    """
    API2: Build Project
    
    Builds frontend and/or backend projects. Uses API1 response as input (optional).
    Returns build result with errors/warnings if any.
    
    **Workflow:**
    1. Executes build command
    2. Captures output and errors
    3. If errors exist → Automatically calls central-agent-ai for suggestions
    4. Returns build result with AI suggestions (if errors occurred)
    
    **Note:** This endpoint automatically calls AI when errors are detected.
    AI suggestions are included in the response under `fix_suggestions` field.
    """
    try:
        # Validate health check response if provided (optional)
        if request.health_check_response:
            # Check if it's a valid health check response
            if isinstance(request.health_check_response, dict):
                health_status = request.health_check_response.get("status")
                if health_status and health_status != "healthy":
                    raise HTTPException(
                        status_code=400,
                        detail=f"Health check failed. System is not ready. Status: {health_status}"
                    )
                elif not health_status:
                    # Invalid format but not critical - just log warning
                    logger.warning(f"Invalid health_check_response format: {request.health_check_response}. Continuing without validation.")
            else:
                logger.warning(f"Invalid health_check_response type: {type(request.health_check_response)}. Continuing without validation.")
        
        # Execute build
        executor = BuildExecutor(request.project_path)
        
        if request.build_type == "frontend":
            result = executor.build_frontend(request.build_command)
        elif request.build_type == "backend":
            result = executor.build_backend()
        elif request.build_type == "both":
            result = executor.build_all()
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid build_type: {request.build_type}. Use 'frontend', 'backend', or 'both'"
            )
        
        # Extract errors and warnings from build log
        build_log = result.get("build_log", "")
        errors = []
        warnings = []
        
        # Simple error/warning detection from build log
        error_keywords = ["error", "failed", "cannot", "missing", "not found", "syntax error"]
        warning_keywords = ["warning", "deprecated", "unused"]
        
        log_lower = build_log.lower()
        log_lines = build_log.split("\n")
        
        for i, line in enumerate(log_lines):
            line_lower = line.lower()
            
            # Check for errors
            if any(keyword in line_lower for keyword in error_keywords):
                if "warning" not in line_lower:  # Don't double-count warnings
                    errors.append({
                        "message": line.strip(),
                        "line_number": i + 1
                    })
            
            # Check for warnings
            if any(keyword in line_lower for keyword in warning_keywords):
                warnings.append({
                    "message": line.strip(),
                    "line_number": i + 1
                })
        
        # Prepare response
        response = {
            "success": result.get("success", False),
            "build_type": request.build_type,
            "build_log": build_log,
            "errors": errors[:10],  # Limit to top 10
            "warnings": warnings[:10],  # Limit to top 10
            "artifacts": result.get("artifacts", []),
            "timestamp": datetime.utcnow().isoformat(),
            "message": "Build completed."
        }
        
        # If errors exist, automatically call central-agent-ai for suggestions
        has_errors = len(errors) > 0
        has_warnings = len(warnings) > 0
        
        if has_errors:
            error_count = len(errors)
            warning_count = len(warnings)
            
            print("\n" + "=" * 80)
            print("🤖 AI SUGGESTION REQUEST")
            print("=" * 80)
            print(f"Errors detected: {error_count} (sending to AI)")
            print(f"Warnings detected: {warning_count} (not sent to AI)")
            print("Calling AI service for fix suggestions...")
            print("=" * 80 + "\n")
            
            logger.info("Errors detected in build. Calling AI for suggestions...")
            
            try:
                # Call central-agent-ai service
                async with httpx.AsyncClient(timeout=180.0) as client:
                    ai_response = await client.post(
                        "http://localhost:8002/api/build/suggestions/get",
                        json={"build_response": response},
                        headers={"Content-Type": "application/json"}
                    )
                    
                    if ai_response.status_code == 200:
                        ai_result = ai_response.json()
                        print("AI suggestions received successfully!\n")
                        logger.info("AI suggestions received")
                        
                        # Print prompt and suggestion from AI result
                        print("\n" + "=" * 80)
                        print("BUILD ROUTES (build-phase) - PROMPT")
                        print("=" * 80)
                        print(f"Prompt:\n{ai_result.get('prompt_sent', 'N/A')}")
                        print("=" * 80 + "\n")
                        
                        print("\n" + "=" * 80)
                        print("BUILD ROUTES (build-phase) - SUGGESTION")
                        print("=" * 80)
                        print(f"Suggestion:\n{ai_result.get('suggestion', 'N/A')}")
                        print("=" * 80 + "\n")
                        
                        # Add AI suggestions to response
                        if ai_result.get("status") != "no_issues":
                            response["fix_suggestions"] = [{
                                "error": {
                                    "message": ai_result.get("error_message", ""),
                                    "build_type": request.build_type
                                },
                                "suggestion": ai_result.get("suggestion", ""),
                                "source": ai_result.get("source", "ai"),
                                "ai_interaction": {
                                    "model_used": ai_result.get("model_used", ""),
                                    "prompt_sent": ai_result.get("prompt_sent", ""),
                                    "raw_response": ai_result.get("raw_response", ""),
                                    "timestamp": ai_result.get("timestamp", datetime.utcnow().isoformat())
                                }
                            }]
                            response["ai_analysis"] = {
                                "status": "suggestions_provided",
                                "source": ai_result.get("source", "ai"),
                                "timestamp": datetime.utcnow().isoformat()
                            }
                        else:
                            response["fix_suggestions"] = []
                    else:
                        logger.warning(f"AI service returned status {ai_response.status_code}: {ai_response.text}")
                        response["ai_error"] = f"AI service returned status {ai_response.status_code}"
            except httpx.TimeoutException:
                logger.error("Timeout calling central-agent-ai service")
                response["ai_error"] = "AI suggestion timeout. Service may be loading."
            except httpx.ConnectError as e:
                logger.error(f"Connection error to central-agent-ai: {e}")
                response["ai_error"] = "Central-agent-ai service is not running. Start it on port 8002."
            except Exception as e:
                logger.error(f"Error calling AI service: {e}")
                response["ai_error"] = f"Failed to get AI suggestions: {str(e)}"
        
        return response
        
    except Exception as e:
        logger.error(f"Build error: {e}")
        raise HTTPException(status_code=500, detail=f"Build failed: {str(e)}")


# ============================================================================
# API3: Get AI Suggestion
# ============================================================================

class SuggestionRequest(BaseModel):
    """Request model for API3: Get AI Suggestion"""
    build_response: Dict[str, Any] = Field(
        ...,
        description="Full build response from API2 (exact output from /api/build/build)",
        example={
            "success": False,
            "build_type": "frontend",
            "errors": [{"message": "Error: Module not found"}],
            "warnings": [],
            "build_log": "...",
            "timestamp": "..."
        }
    )
    
    class Config:
        schema_extra = {
            "example": {
                "build_response": {
                    "success": False,
                    "build_type": "frontend",
                    "errors": [{"message": "Error: Module not found"}],
                    "warnings": [],
                    "build_log": "Error details...",
                    "timestamp": "2025-01-01T00:00:00"
                }
            }
        }


@router.post(
    "/suggestion",
    summary="API3: Get AI Suggestion",
    description="""
    **API3: Get AI Suggestion**
    
    Gets AI-powered suggestions for errors/warnings from build response.
    This endpoint proxies to the agentic-ai service.
    
    **Input:**
    - `build_response`: Full build response from API2 (exact output from /api/build/build)
    
    **Output:**
    - If no errors/warnings → Returns "no_issues" status (no AI call)
    - If errors/warnings exist → Returns AI suggestion (checks RAG first, then uses AI)
    
    **Workflow:**
    1. Extracts errors/warnings from build response
    2. If no issues → Returns "no_issues" (doesn't call AI)
    3. If issues exist:
       - Checks RAG for similar errors
       - If found in RAG → Returns RAG suggestion
       - If not found → Uses DeepSeek AI to generate suggestion
    4. Returns suggestion with source (rag/ai)
    
    **Note:** This endpoint calls the agentic-ai service (http://localhost:8002/api/build/suggestions/get) internally.
    """,
    response_description="AI suggestion for errors/warnings, or 'no_issues' if build was successful"
)
async def api3_get_suggestion(request: SuggestionRequest):
    """
    API3: Get AI Suggestion
    
    Gets AI suggestion for errors/warnings from build response.
    Uses API2 response as input. Proxies to agentic-ai service.
    """
    try:
        build_response = request.build_response
        
        # Extract errors and warnings
        errors = build_response.get("errors", [])
        warnings = build_response.get("warnings", [])
        
        # Check if there are any issues
        has_errors = len(errors) > 0
        has_warnings = len(warnings) > 0
        
        if not has_errors and not has_warnings:
            # No issues - don't call AI
            logger.info("No errors or warnings in build response. Skipping AI call.")
            return {
                "status": "no_issues",
                "message": "Build completed successfully with no errors or warnings. No AI suggestion needed.",
                "build_response": build_response,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Call agentic-ai service
        try:
            logger.info("Calling agentic-ai service for suggestions...")
            
            # First, check if service is available (quick health check)
            try:
                async with httpx.AsyncClient(timeout=5.0) as health_client:
                    health_response = await health_client.get("http://localhost:8002/health")
                    if health_response.status_code != 200:
                        logger.warning(f"Agentic-ai health check returned status {health_response.status_code}")
            except Exception as health_error:
                logger.warning(f"Agentic-ai health check failed: {health_error}. Continuing anyway...")
            
            # Increased timeout to 180 seconds (3 minutes) to allow for model loading on first use
            async with httpx.AsyncClient(timeout=180.0) as client:
                ai_response = await client.post(
                    "http://localhost:8002/api/build/suggestions/get",
                    json={"build_response": build_response},
                    headers={"Content-Type": "application/json"}
                )
                
                if ai_response.status_code == 200:
                    suggestion = ai_response.json()
                    logger.info("AI suggestion received from agentic-ai")
                    return suggestion
                else:
                    logger.error(f"Failed to get AI suggestion: {ai_response.status_code} - {ai_response.text}")
                    raise HTTPException(
                        status_code=ai_response.status_code,
                        detail=f"Failed to get AI suggestion from agentic-ai: {ai_response.text}"
                    )
        except httpx.TimeoutException:
            logger.error("Timeout calling agentic-ai service (180s timeout exceeded)")
            raise HTTPException(
                status_code=504,
                detail="Timeout calling agentic-ai service. The AI model may be loading (first time) or taking longer than expected. Please wait a moment and try again, or check if the agentic-ai service is running on http://localhost:8002"
            )
        except httpx.ConnectError as e:
            logger.error(f"Connection error to agentic-ai service: {e}")
            raise HTTPException(
                status_code=503,
                detail="Agentic-ai service is not running or not accessible. Please ensure it's running on http://localhost:8002. Start it with: cd agentic-ai && python main.py"
            )
        except httpx.RequestError as e:
            logger.error(f"Error connecting to agentic-ai service: {e}")
            raise HTTPException(
                status_code=503,
                detail=f"Agentic-ai service unavailable: {str(e)}. Please ensure it's running on http://localhost:8002"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting suggestion: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get suggestion: {str(e)}")


# ============================================================================
# Note: AI Suggestions available via API3 (/api/build/suggestion)
# This endpoint proxies to agentic-ai service (http://localhost:8002)
# ============================================================================
