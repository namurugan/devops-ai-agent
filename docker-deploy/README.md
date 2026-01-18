# Docker Deployment Project

This project contains all Docker-related deployment logic for the AgenticAI application.

## Structure

```
docker-deploy/
├── main.py                 # FastAPI service entry point (port 8003)
├── requirements.txt        # Python dependencies
├── docker_executor.py      # Docker execution logic
├── docker_routes.py        # Docker API routes
├── docker-compose.yml     # Main docker compose configuration
├── docker-start.bat        # Windows start script for docker compose
├── docker-start.sh         # Linux/Mac start script for docker compose
├── run.bat                 # Windows start script for API service
├── run.sh                  # Linux/Mac start script for API service
├── DOCKER_DEPLOYMENT.md    # Deployment documentation
└── README.md               # This file
```

## Usage

### Quick Start

1. Navigate to the docker-deploy directory:
   ```bash
   cd docker-deploy
   ```

2. Start all services:
   ```bash
   docker compose up --build -d
   ```

   Or use the provided scripts:
   - Windows: `docker-start.bat`
   - Linux/Mac: `./docker-start.sh`

3. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - PostgreSQL: localhost:5432

## Docker Compose Configuration

The `docker-compose.yml` references the backend and frontend directories from the parent directory:
- `../backend` - Backend application code
- `../frontend` - Frontend application code

This allows the docker-deploy project to be separate while still building from the main application directories.

## Docker Deploy API Service

The Docker Deploy API runs as a standalone FastAPI service on **port 8003** (separate from the main backend on port 8000).

### Running the API Service

**Windows:**
```bash
cd docker-deploy
run.bat
```

**Linux/Mac:**
```bash
cd docker-deploy
chmod +x run.sh
./run.sh
```

**Manual:**
```bash
cd docker-deploy
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
python main.py
```

### API Endpoints

- **Base URL**: http://localhost:8003
- **API Docs**: http://localhost:8003/docs
- **Deploy**: POST http://localhost:8003/api/docker/deploy
- **Health**: GET http://localhost:8003/api/docker/health
- **Service Health**: GET http://localhost:8003/health

### API Request Example

```bash
curl -X POST "http://localhost:8003/api/docker/deploy" \
  -H "Content-Type: application/json" \
  -d '{
    "project_path": ".",
    "rebuild": true,
    "detach": true
  }'
```

## Notes

- All Docker-related files have been moved here from the main project
- The docker-compose.yml uses relative paths to reference backend and frontend
- Dockerfiles are kept here for reference but build from parent directories

