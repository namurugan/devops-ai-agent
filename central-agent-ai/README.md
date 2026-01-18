# Agentic AI Project

AI-powered suggestion service that receives errors/warnings from build-phase and provides intelligent fix suggestions with RAG integration.

## Architecture

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│ Build Phase  │────────▶│ Agentic AI   │────────▶│     UI       │
│  (port 8001) │         │  (port 8002) │         │  (port 3001) │
│              │         │              │         │              │
│ Builds only  │         │ AI + RAG     │         │ Shows        │
│ Returns      │         │ Checks RAG    │         │ suggestions  │
│ errors/      │         │ Uses AI if   │         │ User confirms│
│ warnings     │         │ not in RAG    │         │ Stores in RAG│
└──────────────┘         └──────┬────────┘         └──────────────┘
                               │
                               ▼
                        ┌──────────────┐
                        │  RAG Storage │
                        │   (Excel)    │
                        └──────────────┘
```

## Features

- **RAG First**: Checks RAG for similar errors before using AI
- **AI Fallback**: Uses DeepSeek Coder if not found in RAG
- **UI Interface**: Clean web interface for suggestions
- **User Confirmation**: User confirms before storing in RAG
- **Excel Storage**: RAG stored in Excel format
- **Source Tracking**: Knows if suggestion from RAG or AI

## Project Structure

```
agentic-ai/
├── main.py                  # FastAPI application
├── routes.py                # API routes
├── ai_service.py            # DeepSeek Coder AI service
├── rag_service.py           # RAG storage service
├── requirements.txt         # Dependencies
├── rag_suggestions.xlsx     # RAG storage (auto-created)
│
└── frontend/
    ├── src/
    │   ├── App.jsx          # Main app component (shows suggestions only)
    │   ├── components/
    │   │   └── CustomSuggestion.jsx  # Custom error input page
    │   ├── services/
    │   │   └── api.js       # API service
    │   └── main.jsx
    ├── package.json
    └── vite.config.js
```

## API Endpoints

### POST /api/suggestions/get
Get suggestion for errors/warnings from build response (checks RAG first, only calls AI if errors/warnings exist)

**Request:**
```json
{
  "build_response": {
    "success": false,
    "build_type": "frontend",
    "errors": [{"message": "Error: Module not found"}],
    "warnings": [{"message": "Warning: Deprecated API"}],
    "build_log": "...",
    "timestamp": "..."
  }
}
```

**Response (if no issues):**
```json
{
  "status": "no_issues",
  "message": "Build completed successfully with no errors or warnings. No AI suggestion needed.",
  "build_response": {...},
  "timestamp": "..."
}
```

**Response (if issues found):**
```json
{
  "error_message": "Error: Module not found\nWarning: Deprecated API",
  "suggestion": "Install the missing module...",
  "source": "rag",  // or "ai"
  "build_type": "frontend",
  "build_response": {...},
  "similarity": 0.85,  // if from RAG
  "model_used": "...",  // if from AI
  "prompt_sent": "...",  // if from AI
  "raw_response": "..."  // if from AI
}
```

### POST /api/suggestions/confirm
Confirm suggestion and add to RAG (accepts AI suggestion output directly)

**Request:**
```json
{
  "error_message": "Error: Module not found",
  "suggestion": "Install the missing module...",
  "build_type": "python",  // Optional
  "model_used": "...",  // Optional
  "prompt_sent": "...",  // Optional
  "raw_response": "...",  // Optional
  "source": "ai"  // "rag" or "ai"
}
```

**Note:** This endpoint accepts the full AI suggestion response as input (from `/api/suggestions/get`).

### GET /api/suggestions/rag
Get all RAG suggestions

## Workflow

1. **Build Phase** builds project → Returns full build response with errors/warnings
2. **Agentic AI** receives full build response (exact output from API2)
3. **Agentic AI** extracts errors/warnings from build response
4. **If no errors/warnings** → Returns "no_issues" status (doesn't call AI)
5. **If errors/warnings exist**:
   - Checks RAG first (similarity > 50%)
   - **If found in RAG** → Returns RAG suggestion
   - **If not found** → Uses DeepSeek AI to generate suggestion
6. **UI** displays suggestion only (with Accept and Custom Suggestion buttons)
7. **User clicks "Accept Suggestion"** if suggestion works
8. **Stores in RAG** (Excel format) for future use

## Setup

See `SETUP.md` for detailed setup instructions.

## Quick Start

1. **Start Build Phase:**
   ```bash
   cd build-phase
   python main.py
   ```

2. **Start Agentic AI Backend:**
   ```bash
   cd agentic-ai
   python main.py
   ```

3. **Start Agentic AI Frontend:**
   ```bash
   cd agentic-ai/frontend
   npm install
   npm run dev
   ```

4. **Open UI:**
   - http://localhost:3001

## Usage

1. Build project using build-phase (returns full build response)
2. Build response is automatically sent to agentic-ai (or manually via API)
3. Open agentic-ai UI (http://localhost:3001)
4. UI automatically shows suggestion if errors/warnings exist
5. If suggestion works → Click "Accept Suggestion" button
6. Suggestion stored in RAG for future use
7. Use "Custom Suggestion" button to enter custom error messages

## RAG Storage

- **Location**: `agentic-ai/rag_suggestions.xlsx`
- **Format**: Excel file with columns:
  - timestamp
  - error_message
  - suggestion
  - build_type
  - confirmed
  - model_used
  - prompt_sent
  - raw_response
  - source (rag/ai)

## AI Model

- **Model**: `deepseek-ai/deepseek-coder-1.3b-instruct`
- **Prompt**: "Error or warning found in log {error_message} dont write the code, just give the suggestion. application is built using python language."
- **Loading**: Lazy loading (loads on first use)
