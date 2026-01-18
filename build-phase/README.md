# Build Phase Service

Build service for frontend and backend projects. Returns errors and warnings for agentic-ai service.

## Features

- Build frontend projects
- Build backend projects
- Automatic error/warning detection
- Returns errors/warnings for agentic-ai service

## API Endpoints

### API1: Health Check
**Endpoint**: `GET /api/build/health`

Returns system health status.

### API2: Build Project
**Endpoint**: `POST /api/build/build`

Builds frontend and/or backend projects.

**Request:**
```json
{
  "project_path": "..",
  "build_type": "frontend",
  "build_command": "npm run build",
  "health_check_response": {
    "status": "healthy"
  }
}
```

**Response:**
```json
{
  "success": true,
  "build_type": "frontend",
  "build_log": "...",
  "errors": [
    {
      "message": "Error: Module not found",
      "line_number": 5
    }
  ],
  "warnings": [
    {
      "message": "Warning: Deprecated API",
      "line_number": 10
    }
  ],
  "artifacts": ["dist/"],
  "message": "Build completed. Send errors/warnings to agentic-ai service (http://localhost:8002/api/suggestions/get) for AI suggestions."
}
```

## Installation

```bash
cd build-phase
pip install -r requirements.txt
```

## Running

```bash
python main.py
```

Service runs on: **http://localhost:8001**

## Next Steps

After building, send errors/warnings to **agentic-ai service**:
- **Agentic AI Backend**: http://localhost:8002
- **Agentic AI UI**: http://localhost:3001

## Project Structure

```
build-phase/
├── main.py              # FastAPI application
├── build_routes.py      # API routes
├── build_executor.py    # Build execution logic
├── requirements.txt     # Dependencies
└── README.md            # This file
```

## Notes

- Build-phase only builds projects - no AI functionality
- AI suggestions are handled by agentic-ai service
- Send errors/warnings to agentic-ai for suggestions
