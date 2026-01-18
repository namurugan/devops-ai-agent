"""
Docker Routes - Docker Deployment API
Executes docker compose commands and automatically calls AI on errors
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
import logging
import httpx

from docker_executor import DockerExecutor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/docker", tags=["Docker Deployment"])


# ============================================================================
# Request Models
# ============================================================================

class DockerDeployRequest(BaseModel):
    """Request model for Docker deployment"""
    project_path: str = Field(
        default=".",
        description="Path to the docker-deploy directory where docker-compose.yml is located. Default is '.' (current directory)"
    )
    rebuild: bool = Field(
        default=True,
        description="Rebuild images before starting containers"
    )
    detach: bool = Field(
        default=True,
        description="Run containers in detached mode"
    )


# ============================================================================
# API Endpoints
# ============================================================================

@router.post("/deploy")
async def deploy_docker(request: DockerDeployRequest) -> Dict[str, Any]:
    """
    Deploy application using Docker Compose
    
    **Workflow:**
    1. Executes `docker compose up --build -d`
    2. Captures output and errors
    3. If errors exist → Automatically calls central-agent-ai for suggestions
    4. Returns deployment result with AI suggestions (if errors occurred)
    
    **Response:**
    - `success`: Deployment success status
    - `build_log`: Full deployment log
    - `errors`: List of detected errors
    - `warnings`: List of warnings
    - `fix_suggestions`: AI-powered suggestions (if errors occurred)
    """
    try:
        # Execute Docker deployment
        executor = DockerExecutor(request.project_path)
        deploy_result = executor.deploy(
            rebuild=request.rebuild,
            detach=request.detach
        )
        
        # Format errors with context before sending to AI
        errors_with_context = []
        for err in deploy_result.get("errors", []):
            if isinstance(err, dict):
                error_type = err.get("type", "unknown")
                error_msg = err.get("message", str(err))
                
                # Add context based on error type
                if error_type in ["build_error", "file_not_found"] and "docker" not in error_msg.lower():
                    # Build-related errors (Python project building)
                    context_msg = f"This is during building Python project. {error_msg}"
                elif "docker" in error_type or "docker" in error_msg.lower() or "failed to solve" in error_msg.lower():
                    # Docker-related errors
                    context_msg = f"This is a Docker related error. {error_msg}"
                else:
                    # Other errors - default to Docker context since this is docker-deploy
                    context_msg = f"This is a Docker related error. {error_msg}"
                
                errors_with_context.append({
                    "message": context_msg,
                    "type": error_type,
                    "line_number": err.get("line_number")
                })
            else:
                # Fallback for non-dict errors
                errors_with_context.append({
                    "message": f"This is a Docker related error. {str(err)}",
                    "type": "unknown"
                })
        
        # Format response similar to build-phase for central-agent-ai compatibility
        # Only include errors, not warnings
        deploy_response = {
            "success": deploy_result.get("success", False),
            "deploy_type": "docker",
            "build_log": deploy_result.get("build_log", ""),
            "errors": errors_with_context,  # Only errors with context
            "warnings": [],  # Don't send warnings to AI
            "timestamp": deploy_result.get("timestamp", datetime.utcnow().isoformat()),
            "message": deploy_result.get("message", ""),
            "error": deploy_result.get("error")
        }
        
        # If errors exist, automatically call central-agent-ai for suggestions
        if not deploy_result.get("success", False) or len(errors_with_context) > 0:
            error_count = len(errors_with_context)
            warning_count = len(deploy_result.get("warnings", []))
            
            # Extract error messages for printing
            error_messages_for_ai = []
            for err in errors_with_context:
                if isinstance(err, dict):
                    error_messages_for_ai.append(err.get("message", str(err)))
                else:
                    error_messages_for_ai.append(str(err))
            error_message_text = "\n".join(error_messages_for_ai)
            
            print("\n" + "=" * 80)
            print("DOCKER ROUTES (docker-deploy) - ERROR MESSAGE")
            print("=" * 80)
            print(f"Error Message:\n{error_message_text}")
            print("=" * 80 + "\n")
            
            print("\n" + "=" * 80)
            print("AI SUGGESTION REQUEST")
            print("=" * 80)
            print(f"Errors detected: {error_count} (sending to AI)")
            print(f"Warnings detected: {warning_count} (not sent to AI)")
            print("Calling AI service for fix suggestions...")
            print("=" * 80 + "\n")
            
            logger.info("Errors detected in Docker deployment. Calling AI for suggestions...")
            
            try:
                # Call central-agent-ai service - USE DOCKER ENDPOINT, NOT BUILD ENDPOINT
                async with httpx.AsyncClient(timeout=180.0) as client:
                    ai_response = await client.post(
                        "http://localhost:8002/api/docker/suggestions/get",
                        json={"build_response": deploy_response},
                        headers={"Content-Type": "application/json"}
                    )
                    
                    if ai_response.status_code == 200:
                        ai_result = ai_response.json()
                        print("AI suggestions received successfully!\n")
                        logger.info("AI suggestions received")
                        
                        # Print prompt and suggestion from AI result
                        print("\n" + "=" * 80)
                        print("DOCKER ROUTES (docker-deploy) - PROMPT")
                        print("=" * 80)
                        print(f"Prompt:\n{ai_result.get('prompt_sent', 'N/A')}")
                        print("=" * 80 + "\n")
                        
                        print("\n" + "=" * 80)
                        print("DOCKER ROUTES (docker-deploy) - SUGGESTION")
                        print("=" * 80)
                        print(f"Suggestion:\n{ai_result.get('suggestion', 'N/A')}")
                        print("=" * 80 + "\n")
                        
                        # Add AI suggestions to response
                        if ai_result.get("status") != "no_issues":
                            deploy_response["fix_suggestions"] = [{
                                "error": {
                                    "message": ai_result.get("error_message", ""),
                                    "type": "docker_deployment_error"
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
                            deploy_response["ai_analysis"] = {
                                "status": "error",
                                "errors": deploy_result.get("errors", []),
                                "warnings": deploy_result.get("warnings", [])
                            }
                        else:
                            deploy_response["fix_suggestions"] = []
                    else:
                        logger.warning(f"AI service returned status {ai_response.status_code}: {ai_response.text}")
                        
            except httpx.TimeoutException:
                logger.error("Timeout calling central-agent-ai service")
                deploy_response["ai_error"] = "AI suggestion timeout. Service may be loading."
            except httpx.ConnectError as e:
                logger.error(f"Connection error to central-agent-ai: {e}")
                deploy_response["ai_error"] = "Central-agent-ai service is not running. Start it on port 8002."
            except Exception as e:
                logger.error(f"Error calling AI service: {e}")
                deploy_response["ai_error"] = f"Failed to get AI suggestions: {str(e)}"
        
        return deploy_response
        
    except Exception as e:
        logger.error(f"Docker deployment error: {e}")
        raise HTTPException(status_code=500, detail=f"Docker deployment failed: {str(e)}")


@router.get("/health")
def docker_health_check():
    """Check Docker availability"""
    try:
        executor = DockerExecutor(".")
        docker_available = executor.check_docker_available()
        compose_file_exists = executor.check_docker_compose_file()
        
        return {
            "status": "healthy" if docker_available and compose_file_exists else "unhealthy",
            "docker_available": docker_available,
            "docker_compose_file_exists": compose_file_exists,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

