# Agentic AI Frontend

Simple React frontend for the Agentic AI Suggestion Service.

## Features

- Text box to display AI suggestions (with scroll bar)
- Button to get AI suggestions
- Button to add suggestions to RAG
- Loader while fetching suggestions
- No polling - only calls API when button is clicked

## Setup

1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```

2. Start development server:
   ```bash
   npm run dev
   ```

3. Open browser:
   - http://localhost:3001

## Usage

1. Click "Get AI Suggestion" button to fetch a suggestion
2. Wait for the suggestion to appear in the text box
3. Review the suggestion
4. Click "Add to RAG" to save the suggestion to RAG storage

