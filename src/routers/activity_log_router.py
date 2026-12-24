"""Activity log endpoint for managers and admins."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from activity_log.activity_log_model import ActivityLogResponse
from activity_log.activity_log_schema import ActivityLogSchema
from constants.employee_roles import EmployeeRole
from database import get_db
from routers.auth_dependencies import require_role

router = APIRouter(prefix="/activity-log", tags=["activity_log"])


@router.get("/", response_model=list[ActivityLogResponse])
def get_activity_log(
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    _user=Depends(require_role(EmployeeRole.MANAGER, EmployeeRole.ADMIN)),
):
    """Return the most recent entries, newest first."""
    return (
        db.query(ActivityLogSchema)
        .order_by(ActivityLogSchema.id.desc())
        .limit(limit)
        .all()
    )
