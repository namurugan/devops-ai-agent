"""
Agentic AI Service - Main Application
Receives errors/warnings from build-phase and provides AI suggestions
"""

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from datetime import datetime
import logging
import sys
import time

# Configure logging BEFORE importing routes to ensure all modules use it
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.StreamHandler(sys.stdout)  # Explicitly use stdout
    ],
    force=True
)

# Force stdout to be unbuffered for immediate output
sys.stdout.reconfigure(line_buffering=True)

print("\n" + "=" * 80)
print("STARTING AGENTIC AI SERVICE")
print("=" * 80)
print("Logging configured - all messages will appear in terminal")
print("=" * 80 + "\n")

# Track service start time for metrics
_service_start_time = time.time()

from build_routes import router as build_router, legacy_router as build_legacy_router
from docker_routes import router as docker_router
from automation_routes import router as automation_router
from automation_trigger_routes import router as automation_trigger_router

app = FastAPI(
    title="Agentic AI Service",
    description="""
    ## AI-Powered Suggestion Service
    
    Receives errors/warnings from build-phase, docker-deploy, and automation tests and provides intelligent fix suggestions.
    
    ### Features:
    - Checks RAG first for similar issues
    - Uses DeepSeek Coder AI for new suggestions
    - Stores confirmed suggestions in RAG (Excel)
    - UI for displaying and confirming suggestions
    - Separate services for build-phase, docker-deploy, and automation tests
    
    ### Workflow:
    1. Receives error/warning from build-phase, docker-deploy, or automation tests
    2. Checks RAG for similar errors
    3. If found → Returns RAG suggestion
    4. If not found → Uses AI to generate suggestion
    5. User confirms if suggestion works
    6. Stores confirmed suggestion in RAG
    
    ### Endpoints:
    - Build-phase: `/api/build/suggestions/*`
    - Docker-deploy: `/api/docker/suggestions/*`
    - Automation tests: `/api/automation/suggestions/*`
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(build_router)
app.include_router(build_legacy_router)  # Backward compatibility for /api/suggestions/*
app.include_router(docker_router)
app.include_router(automation_router)
app.include_router(automation_trigger_router)

# Log that routes are registered
print("\n" + "=" * 80)
print("ROUTES REGISTERED:")
print("   - Build routes: /api/build/suggestions/*")
print("   - Docker routes: /api/docker/suggestions/*")
print("   - Automation routes: /api/automation/suggestions/*")
print("   - Automation trigger: /api/automation/trigger")
print("   - Automation suggestions: /api/automation/suggestions")
print("=" * 80 + "\n")


@app.get("/")
async def root():
    return {
        "message": "Agentic AI Service",
        "version": "1.0.0",
        "description": "AI-powered suggestion service for build errors/warnings and automation test failures",
        "ai_model": "deepseek-ai/deepseek-coder-1.3b-instruct",
        "endpoints": {
            "build": {
                "get_suggestion": "POST /api/build/suggestions/get",
                "confirm_suggestion": "POST /api/build/suggestions/confirm",
                "get_rag": "GET /api/build/suggestions/rag",
                "get_latest": "GET /api/build/suggestions/latest"
            },
            "docker": {
                "get_suggestion": "POST /api/docker/suggestions/get",
                "confirm_suggestion": "POST /api/docker/suggestions/confirm",
                "get_rag": "GET /api/docker/suggestions/rag",
                "get_latest": "GET /api/docker/suggestions/latest"
            },
            "automation": {
                "get_suggestion": "POST /api/automation/suggestions/get",
                "confirm_suggestion": "POST /api/automation/suggestions/confirm",
                "get_latest": "GET /api/automation/suggestions/latest",
                "trigger_tests": "POST /api/automation/trigger",
                "get_suggestions": "GET /api/automation/suggestions"
            }
        },
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "agentic-ai",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/metrics")
def metrics():
    """Prometheus-compatible metrics endpoint"""
    uptime_seconds = time.time() - _service_start_time
    status_value = 1  # 1 = healthy, 0 = unhealthy
    
    # Prometheus exposition format
    metrics_text = f"""# HELP service_uptime_seconds Service uptime in seconds
# TYPE service_uptime_seconds gauge
service_uptime_seconds {int(uptime_seconds)}

# HELP service_info Service information
# TYPE service_info gauge
service_info{{service="agentic-ai",version="1.0.0"}} 1

# HELP service_status Service health status (1=healthy, 0=unhealthy)
# TYPE service_status gauge
service_status{{service="agentic-ai"}} {status_value}

# HELP http_requests_total Total number of HTTP requests
# TYPE http_requests_total counter
http_requests_total{{service="agentic-ai"}} 0

# HELP http_requests_in_flight Current number of HTTP requests being processed
# TYPE http_requests_in_flight gauge
http_requests_in_flight{{service="agentic-ai"}} 0
"""
    return Response(content=metrics_text, media_type="text/plain")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)

