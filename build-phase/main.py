"""
Build Phase Service - Main Application
Simplified build service with DeepSeek Coder AI
"""

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from datetime import datetime
import time

from build_routes import router as build_router

# Track service start time for metrics
_service_start_time = time.time()

app = FastAPI(
    title="Build Phase Service",
    description="""
    ## Build Service - Frontend and Backend
    
    This service builds frontend and backend projects and returns errors/warnings.
    
    ### Features:
    - Build frontend projects
    - Build backend projects
    - Automatic error/warning detection
    - Returns errors/warnings for agentic-ai service
    
    ### API Flow:
    1. **API1** (`/api/build/health`) - Health check
    2. **API2** (`/api/build/build`) - Build project (uses API1 response)
    3. **API3** (`/api/build/suggestion`) - Get AI suggestion (uses API2 response)
    
    ### Workflow:
    1. Check health: `GET /api/build/health`
    2. Build project: `POST /api/build/build`
    3. Get AI suggestion: `POST /api/build/suggestion` (with API2 response)
    
    ### AI Integration:
    - API3 automatically calls agentic-ai service (http://localhost:8002)
    - If no errors/warnings → Returns "no_issues" (no AI call)
    - If errors/warnings exist → Returns AI suggestion (checks RAG first)
    """,
    version="3.0.0",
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

# Include build routes
app.include_router(build_router)


@app.get("/")
async def root():
    return {
        "message": "Build Phase Service",
        "version": "3.0.0",
        "description": "Builds frontend and backend projects. Returns errors/warnings for agentic-ai service.",
        "endpoints": {
            "api1_health": "/api/build/health",
            "api2_build": "/api/build/build",
            "api3_suggestion": "/api/build/suggestion"
        },
        "agentic_ai_service": "http://localhost:8002",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """General health check"""
    return {
        "status": "healthy",
        "service": "build-phase",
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
service_info{{service="build-phase",version="3.0.0"}} 1

# HELP service_status Service health status (1=healthy, 0=unhealthy)
# TYPE service_status gauge
service_status{{service="build-phase"}} {status_value}

# HELP http_requests_total Total number of HTTP requests
# TYPE http_requests_total counter
http_requests_total{{service="build-phase"}} 0

# HELP http_requests_in_flight Current number of HTTP requests being processed
# TYPE http_requests_in_flight gauge
http_requests_in_flight{{service="build-phase"}} 0
"""
    return Response(content=metrics_text, media_type="text/plain")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
