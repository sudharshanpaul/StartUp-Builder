# Startup Builder

This project now includes:

- FastAPI backend with the same multi-agent workflow stages from your notebook
- React frontend (non-chat interface) with an orange visual theme
- Live workflow graph with running node highlight
- Completed-node hover cards showing node outputs
- Markdown report rendering and markdown download button

## Project Structure

- `backend/` FastAPI API and workflow engine
- `frontend/` React + Vite UI
- `testing.ipynb` original notebook workflow reference

## Run Backend

1. Install dependencies:
   - `pip install -r requirements.txt`
2. Start API:
   - `uvicorn backend.main:app --reload --port 8000`

## Run Frontend

1. Go to frontend directory:
   - `cd frontend`
2. Install dependencies:
   - `npm install`
3. Start app:
   - `npm run dev`

Frontend runs on `http://127.0.0.1:5173` and proxies `/api` to backend `http://127.0.0.1:8000`.

## API Endpoints

- `GET /api/health`
- `GET /api/workflow-graph`
- `POST /api/analyze`
- `POST /api/analyze/stream` (SSE for live node updates)

## Notes

- This backend now follows the notebook workflow using real API calls (Gemini, Groq, Tavily) and does not use synthetic fallback outputs.
- Ensure `GOOGLE_API_KEY`, `GROQ_API_KEY`, and `TAVILY_API_KEY` are set before running.
- Workflow preserves the same node order and critic retry behavior from notebook logic.
