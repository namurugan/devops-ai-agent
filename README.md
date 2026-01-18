# Agentic AI Project

Main project with separate services for build and AI suggestions.

## Project Structure

```
AgenticAI/
├── build-phase/          # Build service (port 8001)
│   ├── main.py
│   ├── build_routes.py
│   ├── build_executor.py
│   ├── requirements.txt
│   └── README.md
│
├── agentic-ai/          # AI suggestion service (port 8002, UI 3001)
│   ├── backend/
│   │   ├── main.py
│   │   ├── routes.py
│   │   ├── ai_service.py
│   │   ├── rag_service.py
│   │   └── requirements.txt
│   ├── frontend/
│   │   └── src/
│   └── README.md
│
├── frontend/            # Main project frontend
├── backend/             # Main project backend
└── README.md           # This file
```

## Services

### 1. Build Phase
- **Location**: `build-phase/`
- **Port**: 8001
- **Purpose**: Builds frontend and backend projects
- **APIs**: Health check, Build

### 2. Agentic AI
- **Location**: `agentic-ai/`
- **Ports**: 8002 (backend), 3001 (frontend)
- **Purpose**: AI-powered suggestions with RAG
- **Features**: RAG checking, AI suggestions, UI for confirmation

## Quick Start

### Build Phase
```bash
cd build-phase
pip install -r requirements.txt
python main.py
```

### Agentic AI
```bash
# Backend
cd agentic-ai/backend
pip install -r requirements.txt
python main.py

# Frontend
cd agentic-ai/frontend
npm install
npm run dev
```

## Workflow

1. Build Phase builds project → Returns errors/warnings
2. Send errors to Agentic AI → Checks RAG first
3. If found in RAG → Returns RAG suggestion
4. If not found → Uses AI to generate suggestion
5. UI shows suggestion → User confirms
6. Stores in RAG (Excel) for future use

## Documentation

- Build Phase: See `build-phase/README.md`
- Agentic AI: See `agentic-ai/README.md`
