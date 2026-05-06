from app.models import AuditEvent


class AuditLog:
    """Append-only audit sink; replace with PostgreSQL/Elasticsearch in production."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> None:
        self._events.append(event)

    def list_events(self) -> list[AuditEvent]:
        return list(self._events)
