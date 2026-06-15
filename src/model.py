from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

STATUS_SCHEDULED = "scheduled"
STATUS_FIRED = "fired"
STATUS_CANCELLED = "cancelled"


@dataclass(slots=True)
class Alarm:
    id: str
    when: datetime
    label: str = ""
    status: str = STATUS_SCHEDULED
    created_at: datetime = field(default_factory=datetime.now)
    fired_at: datetime | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "when": self.when.isoformat(timespec="seconds"),
            "label": self.label,
            "status": self.status,
            "created_at": self.created_at.isoformat(timespec="seconds"),
            "fired_at": self.fired_at.isoformat(timespec="seconds")
            if self.fired_at
            else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Alarm":
        return cls(
            id=str(data["id"]),
            when=datetime.fromisoformat(data["when"]),
            label=str(data.get("label", "")),
            status=str(data.get("status", STATUS_SCHEDULED)),
            created_at=datetime.fromisoformat(data["created_at"])
            if data.get("created_at")
            else datetime.now(),
            fired_at=datetime.fromisoformat(data["fired_at"])
            if data.get("fired_at")
            else None,
        )
