from collections import deque

from app.models import DashboardSummary, IncidentRecord, Severity


class IncidentStore:
    def __init__(self, limit: int = 100) -> None:
        self._incidents: deque[IncidentRecord] = deque(maxlen=limit)

    def add(self, incident: IncidentRecord) -> None:
        self._incidents.appendleft(incident)

    def list_recent(self, limit: int = 20) -> list[IncidentRecord]:
        return list(self._incidents)[:limit]

    def summary(self, limit: int = 8) -> DashboardSummary:
        incidents = list(self._incidents)
        return DashboardSummary(
            total_incidents=len(incidents),
            high_alerts=sum(1 for item in incidents if item.decision.severity == Severity.high),
            medium_alerts=sum(1 for item in incidents if item.decision.severity == Severity.medium),
            low_alerts=sum(1 for item in incidents if item.decision.severity == Severity.low),
            active_locations=sorted({item.observation.location or "Unknown" for item in incidents})[:6],
            recent_incidents=incidents[:limit],
        )


incident_store = IncidentStore()
