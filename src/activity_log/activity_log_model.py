"""Response model for activity log entries."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ActivityLogResponse(BaseModel):
    """One activity log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    at: datetime
    employee_name: str
    action: str
    item_type: str
    item_name: str
    details: str
