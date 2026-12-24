"""Table holding the history of who changed what, and when."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text

from database import Base


class ActivityLogSchema(Base):
    """One entry in the activity log. Names are copied so history never shifts."""

    __tablename__ = "activity_log"

    id = Column(Integer, primary_key=True)
    at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    employee_id = Column(Integer, nullable=True)
    employee_name = Column(String, nullable=False)
    action = Column(String, nullable=False)
    item_type = Column(String, nullable=False)
    item_name = Column(String, nullable=False)
    details = Column(Text, nullable=False, default="")
