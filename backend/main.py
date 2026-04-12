from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .schemas import AnalyzeRequest, AnalyzeResult
from .workflow_engine import get_workflow_graph, run_workflow_once, stream_workflow_events

app = FastAPI(title="Startup Builder API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/workflow-graph")
def workflow_graph() -> dict:
    return get_workflow_graph().model_dump()


@app.post("/api/analyze", response_model=AnalyzeResult)
def analyze(request: AnalyzeRequest) -> AnalyzeResult:
    result = run_workflow_once(request.idea)
    return AnalyzeResult(**result)


@app.post("/api/analyze/stream")
def analyze_stream(request: AnalyzeRequest) -> StreamingResponse:
    generator = stream_workflow_events(request.idea)
    return StreamingResponse(generator, media_type="text/event-stream")
