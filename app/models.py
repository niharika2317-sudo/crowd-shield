from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Severity(str, Enum):
    low = "LOW"
    medium = "MEDIUM"
    high = "HIGH"


class BehaviorType(str, Enum):
    normal = "NORMAL"
    overcrowding = "OVERCROWDING"
    panic_stampede = "PANIC_OR_STAMPEDE"
    aggressive_conflict = "AGGRESSIVE_CONFLICT"
    wrong_way_flow = "WRONG_WAY_FLOW"
    unusual_dispersion = "UNUSUAL_DISPERSION"
    loitering_risk = "LOITERING_RISK"
    fall_or_collapse = "FALL_OR_COLLAPSE"
    restricted_zone_breach = "RESTRICTED_ZONE_BREACH"


class CrowdObservation(BaseModel):
    location: str | None = None
    source_camera: str = "camera-01"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    snapshot_path: str | None = None
    video_clip_path: str | None = None

    people_count: int = Field(..., ge=0)
    density: float = Field(..., ge=0.0, le=1.0)
    avg_speed: float = Field(..., ge=0.0)
    speed_spike: float = Field(0.0, ge=0.0)
    direction_variance: float = Field(..., ge=0.0)
    stationary_ratio: float = Field(0.0, ge=0.0, le=1.0)
    aggression_score: float = Field(0.0, ge=0.0, le=1.0)
    collapse_count: int = Field(0, ge=0)
    restricted_zone_ratio: float = Field(0.0, ge=0.0, le=1.0)
    exit_blockage_score: float = Field(0.0, ge=0.0, le=1.0)
    wrong_way_ratio: float = Field(0.0, ge=0.0, le=1.0)

    metadata: dict[str, Any] = Field(default_factory=dict)


class DetectionFeatureSet(BaseModel):
    behavior_types: list[BehaviorType]
    summary: str


class DecisionResult(BaseModel):
    severity: Severity
    confidence: float = Field(..., ge=0.0, le=1.0)
    reason: str
    primary_behavior: BehaviorType


class NotificationResult(BaseModel):
    channel: str
    recipient: str
    status: str
    detail: str


class ResponseAction(BaseModel):
    team: str
    action: str
    status: str


class EvidenceRecord(BaseModel):
    event_id: str
    saved_to: str
    log_path: str


class IncidentRecord(BaseModel):
    event_id: str
    observation: CrowdObservation
    features: DetectionFeatureSet
    decision: DecisionResult
    notifications: list[NotificationResult]
    actions: list[ResponseAction]
    evidence: EvidenceRecord
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DashboardSummary(BaseModel):
    total_incidents: int
    high_alerts: int
    medium_alerts: int
    low_alerts: int
    active_locations: list[str]
    recent_incidents: list[IncidentRecord]


class DemoScenario(str, Enum):
    normal = "normal"
    overcrowding = "overcrowding"
    stampede = "stampede"
    conflict = "conflict"
    wrong_way = "wrong_way"
    loitering = "loitering"
    collapse = "collapse"


class WebcamFrameRequest(BaseModel):
    frame_data: str
    location: str | None = None
    source_camera: str = "browser-webcam"
