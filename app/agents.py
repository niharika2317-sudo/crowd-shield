import json
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from twilio.base.exceptions import TwilioException
from twilio.rest import Client

from app.config import settings
from app.models import (
    BehaviorType,
    CrowdObservation,
    DecisionResult,
    DetectionFeatureSet,
    EvidenceRecord,
    IncidentRecord,
    NotificationResult,
    ResponseAction,
    Severity,
)


@dataclass(slots=True)
class DetectionAgent:
    def normalize(self, observation: CrowdObservation) -> CrowdObservation:
        if observation.location:
            return observation
        return observation.model_copy(update={"location": settings.default_location})


@dataclass(slots=True)
class BehaviorAnalysisAgent:
    def analyze(self, observation: CrowdObservation) -> DetectionFeatureSet:
        behaviors: list[BehaviorType] = []

        if observation.collapse_count > 0:
            behaviors.append(BehaviorType.fall_or_collapse)

        if observation.aggression_score >= 0.7:
            behaviors.append(BehaviorType.aggressive_conflict)

        if observation.avg_speed >= 2.8 and observation.density >= 0.78 and observation.exit_blockage_score >= 0.45:
            behaviors.append(BehaviorType.panic_stampede)

        if observation.density >= 0.82 or observation.people_count >= 180:
            behaviors.append(BehaviorType.overcrowding)

        if observation.wrong_way_ratio >= 0.35:
            behaviors.append(BehaviorType.wrong_way_flow)

        if observation.direction_variance >= 0.62 and observation.speed_spike >= 0.45:
            behaviors.append(BehaviorType.unusual_dispersion)

        if observation.stationary_ratio >= 0.7 and observation.people_count >= 18:
            behaviors.append(BehaviorType.loitering_risk)

        if observation.restricted_zone_ratio >= 0.18:
            behaviors.append(BehaviorType.restricted_zone_breach)

        if not behaviors:
            behaviors.append(BehaviorType.normal)

        return DetectionFeatureSet(
            behavior_types=behaviors,
            summary=self._summary(behaviors),
        )

    def _summary(self, behaviors: list[BehaviorType]) -> str:
        labels = [item.value.replace("_", " ").title() for item in behaviors if item != BehaviorType.normal]
        if not labels:
            return "Crowd activity appears normal."
        return "Detected behaviors: " + ", ".join(labels) + "."


@dataclass(slots=True)
class DecisionAgent:
    def classify(self, observation: CrowdObservation, features: DetectionFeatureSet) -> DecisionResult:
        if any(
            behavior in features.behavior_types
            for behavior in (
                BehaviorType.panic_stampede,
                BehaviorType.aggressive_conflict,
                BehaviorType.fall_or_collapse,
            )
        ):
            return DecisionResult(
                severity=Severity.high,
                confidence=0.95,
                reason="Immediate emergency response required due to high-risk crowd behavior.",
                primary_behavior=self._pick_primary(features.behavior_types),
            )

        if any(
            behavior in features.behavior_types
            for behavior in (
                BehaviorType.restricted_zone_breach,
                BehaviorType.wrong_way_flow,
                BehaviorType.unusual_dispersion,
                BehaviorType.overcrowding,
            )
        ):
            return DecisionResult(
                severity=Severity.medium,
                confidence=0.82,
                reason="Security intervention recommended before the situation escalates.",
                primary_behavior=self._pick_primary(features.behavior_types),
            )

        if BehaviorType.loitering_risk in features.behavior_types:
            return DecisionResult(
                severity=Severity.low,
                confidence=0.73,
                reason="Suspicious stationary crowd pattern detected and logged for monitoring.",
                primary_behavior=BehaviorType.loitering_risk,
            )

        return DecisionResult(
            severity=Severity.low,
            confidence=0.64,
            reason="No significant abnormal crowd behavior detected.",
            primary_behavior=BehaviorType.normal,
        )

    def _pick_primary(self, behaviors: list[BehaviorType]) -> BehaviorType:
        priority = [
            BehaviorType.panic_stampede,
            BehaviorType.fall_or_collapse,
            BehaviorType.aggressive_conflict,
            BehaviorType.restricted_zone_breach,
            BehaviorType.wrong_way_flow,
            BehaviorType.overcrowding,
            BehaviorType.unusual_dispersion,
            BehaviorType.loitering_risk,
            BehaviorType.normal,
        ]
        for candidate in priority:
            if candidate in behaviors:
                return candidate
        return BehaviorType.normal


@dataclass(slots=True)
class NotificationAgent:
    def notify(
        self,
        event_id: str,
        observation: CrowdObservation,
        features: DetectionFeatureSet,
        decision: DecisionResult,
    ) -> list[NotificationResult]:
        recipients = self._recipients_for(decision.severity)
        message = self._build_message(event_id, observation, features, decision)
        return [self._dispatch(message, label, phone) for label, phone in recipients]

    def _recipients_for(self, severity: Severity) -> list[tuple[str, str]]:
        team_recipients = self._team_recipients()

        if severity in (Severity.high, Severity.medium):
            return team_recipients
        return [("control-room", "internal")]

    def _team_recipients(self) -> list[tuple[str, str]]:
        recipients = [
            ("team-member-1", settings.team_member_1_phone),
            ("team-member-2", settings.team_member_2_phone),
            ("team-member-3", settings.team_member_3_phone),
            ("team-member-4", settings.team_member_4_phone),
        ]
        return [(label, phone) for label, phone in recipients if phone]

    def _build_message(
        self,
        event_id: str,
        observation: CrowdObservation,
        features: DetectionFeatureSet,
        decision: DecisionResult,
    ) -> str:
        snapshot = observation.snapshot_path or "No snapshot attached"
        return (
            f"[{decision.severity.value}] Incident {event_id}\n"
            f"Behavior: {decision.primary_behavior.value}\n"
            f"Location: {observation.location}\n"
            f"Camera: {observation.source_camera}\n"
            f"People: {observation.people_count}\n"
            f"Time: {observation.timestamp.isoformat()}\n"
            f"Summary: {features.summary}\n"
            f"Action: {decision.reason}\n"
            f"Snapshot: {snapshot}\n"
            f"Video: {observation.video_clip_path or 'No video attached'}"
        )

    def _dispatch(self, message: str, label: str, recipient: str) -> NotificationResult:
        if label == "control-room":
            return NotificationResult(
                channel="internal-log",
                recipient="control-room",
                status="recorded",
                detail=f"Monitoring alert stored: {message}",
            )

        if not settings.authorities_sms_enabled:
            return NotificationResult(
                channel="sms",
                recipient=recipient or f"missing-{label}-number",
                status="simulated",
                detail=f"SMS simulation for {label}: {message}",
            )

        if not recipient:
            return NotificationResult(
                channel="sms",
                recipient=f"missing-{label}-number",
                status="failed",
                detail=f"Missing phone number for {label}.",
            )

        try:
            client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
            client.messages.create(
                body=message,
                from_=settings.twilio_from_number,
                to=recipient,
            )
        except TwilioException as exc:
            return NotificationResult(
                channel="sms",
                recipient=recipient,
                status="failed",
                detail=str(exc),
            )

        return NotificationResult(
            channel="sms",
            recipient=recipient,
            status="sent",
            detail=f"Alert sent to {label}.",
        )


@dataclass(slots=True)
class ResponseAgent:
    def act(self, decision: DecisionResult) -> list[ResponseAction]:
        if decision.severity == Severity.high:
            return [
                ResponseAction(team="team", action="Notify all team members immediately", status="triggered"),
                ResponseAction(team="team", action="Review dashboard evidence and incident details", status="triggered"),
                ResponseAction(team="team", action="Escalate manually if a real emergency is confirmed", status="triggered"),
            ]
        if decision.severity == Severity.medium:
            return [
                ResponseAction(team="team", action="Notify all team members for review", status="triggered"),
                ResponseAction(team="team", action="Monitor dashboard and verify evidence", status="triggered"),
            ]
        return [ResponseAction(team="system", action="Continue passive monitoring", status="logged")]


@dataclass(slots=True)
class EvidenceAgent:
    def store(
        self,
        event_id: str,
        observation: CrowdObservation,
        features: DetectionFeatureSet,
        decision: DecisionResult,
    ) -> EvidenceRecord:
        evidence_dir = Path(settings.evidence_dir)
        evidence_dir.mkdir(parents=True, exist_ok=True)

        payload = {
            "event_id": event_id,
            "observation": observation.model_dump(mode="json"),
            "features": features.model_dump(mode="json"),
            "decision": decision.model_dump(mode="json"),
        }
        event_path = evidence_dir / f"{event_id}.json"
        event_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        log_path = evidence_dir / "incident.log"
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(
                f"{observation.timestamp.isoformat()} | {event_id} | {decision.severity.value} | "
                f"{decision.primary_behavior.value} | {observation.location}\n"
            )

        return EvidenceRecord(
            event_id=event_id,
            saved_to=str(event_path),
            log_path=str(log_path),
        )


class EmergencyOrchestrator:
    def __init__(self) -> None:
        self.detection_agent = DetectionAgent()
        self.behavior_agent = BehaviorAnalysisAgent()
        self.decision_agent = DecisionAgent()
        self.notification_agent = NotificationAgent()
        self.response_agent = ResponseAgent()
        self.evidence_agent = EvidenceAgent()

    def run(self, incoming_observation: CrowdObservation) -> IncidentRecord:
        observation = self.detection_agent.normalize(incoming_observation)
        event_id = f"evt-{uuid4().hex[:10]}"
        features = self.behavior_agent.analyze(observation)
        decision = self.decision_agent.classify(observation, features)
        notifications = self.notification_agent.notify(event_id, observation, features, decision)
        actions = self.response_agent.act(decision)
        evidence = self.evidence_agent.store(event_id, observation, features, decision)

        return IncidentRecord(
            event_id=event_id,
            observation=observation,
            features=features,
            decision=decision,
            notifications=notifications,
            actions=actions,
            evidence=evidence,
        )
