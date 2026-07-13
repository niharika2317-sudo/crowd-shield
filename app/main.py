from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.agents import EmergencyOrchestrator
from app.config import settings
from app.demo import build_demo_observation
from app.media_analysis import (
    MediaAnalysisError,
    analyze_image_file,
    analyze_video_file,
    save_base64_frame,
    save_upload_bytes,
)
from app.models import CrowdObservation, DashboardSummary, DemoScenario, IncidentRecord, WebcamFrameRequest
from app.state import incident_store

app = FastAPI(title=settings.app_name)
orchestrator = EmergencyOrchestrator()

base_dir = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(base_dir / "templates"))
app.mount("/static", StaticFiles(directory=str(base_dir / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "app_name": settings.app_name,
            "dashboard_title": settings.dashboard_title,
        },
    )


@app.get("/api/health")
def healthcheck() -> dict[str, str]:
    return {
        "app": settings.app_name,
        "status": "running",
        "message": "Detection -> Analysis -> Decision -> Notification -> Response -> Evidence",
    }


@app.get("/api/dashboard", response_model=DashboardSummary)
def get_dashboard() -> DashboardSummary:
    return incident_store.summary()


@app.get("/api/incidents", response_model=list[IncidentRecord])
def get_incidents(limit: int = 20) -> list[IncidentRecord]:
    return incident_store.list_recent(limit=limit)


@app.post("/api/events/analyze", response_model=IncidentRecord)
def analyze_event(observation: CrowdObservation) -> IncidentRecord:
    incident = orchestrator.run(observation)
    incident_store.add(incident)
    return incident


@app.post("/api/events/analyze/webcam", response_model=IncidentRecord)
def analyze_webcam_frame(payload: WebcamFrameRequest) -> IncidentRecord:
    try:
        frame_path = save_base64_frame(payload.frame_data)
        observation = analyze_image_file(
            frame_path,
            payload.location or settings.default_location,
            payload.source_camera,
        )
    except MediaAnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    incident = orchestrator.run(observation)
    incident_store.add(incident)
    return incident


@app.post("/api/events/analyze/upload", response_model=IncidentRecord)
async def analyze_uploaded_video(
    file: UploadFile = File(...),
    location: str | None = Form(default=None),
    source_camera: str = Form(default="uploaded-video"),
) -> IncidentRecord:
    try:
        saved_path = save_upload_bytes(file.filename, await file.read())
        observation = analyze_video_file(saved_path, location or settings.default_location, source_camera)
    except MediaAnalysisError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    incident = orchestrator.run(observation)
    incident_store.add(incident)
    return incident


@app.post("/api/events/demo/{scenario}", response_model=IncidentRecord)
def demo_alert(scenario: DemoScenario) -> IncidentRecord:
    observation = build_demo_observation(scenario, settings.default_location)
    incident = orchestrator.run(observation)
    incident_store.add(incident)
    return incident
