"""
Docker Deploy API Service
Standalone FastAPI service for Docker deployment operations
Runs on port 8003 (separate from backend on 8000)
"""

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import logging
import time
from datetime import datetime

from docker_routes import router as docker_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Track service start time for metrics
_service_start_time = time.time()

app = FastAPI(
    title="Docker Deploy API",
    description="Docker deployment service for AgenticAI application",
    version="1.0.0"
)

# CORS middleware - allow requests from frontend and other services
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://frontend:80",
        "http://task-manager-frontend:80",
        "http://localhost:8000",  # Backend
        "http://localhost:8002",  # Central Agent AI
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include docker routes
app.include_router(docker_router)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Docker Deploy API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "deploy": "/api/docker/deploy",
            "health": "/api/docker/health"
        }
    }

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "docker-deploy-api",
        "port": 8003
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
service_info{{service="docker-deploy-api",version="1.0.0",port="8003"}} 1

# HELP service_status Service health status (1=healthy, 0=unhealthy)
# TYPE service_status gauge
service_status{{service="docker-deploy-api"}} {status_value}

# HELP http_requests_total Total number of HTTP requests
# TYPE http_requests_total counter
http_requests_total{{service="docker-deploy-api"}} 0

# HELP http_requests_in_flight Current number of HTTP requests being processed
# TYPE http_requests_in_flight gauge
http_requests_in_flight{{service="docker-deploy-api"}} 0
"""
    return Response(content=metrics_text, media_type="text/plain")

if __name__ == "__main__":
    logger.info("Starting Docker Deploy API on port 8003...")
    uvicorn.run(app, host="0.0.0.0", port=8003)

