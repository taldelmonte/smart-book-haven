from dataclasses import dataclass
from uuid import UUID


@dataclass
class AppendEventResult:
    event_id: int
    aggregate_id: UUID
    event_type: str
    version: int
