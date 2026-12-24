"""FastAPI dependencies that restrict endpoints by employee role."""

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from constants.employee_roles import EmployeeRole
from database import get_db
from routers.secure_login_router import get_current_employee, oauth2_scheme


def require_role(*roles: EmployeeRole):
    """
    Build a dependency that only admits active employees with one of `roles`.

    The role is read from the database rather than the token, so a role
    change or deactivation takes effect immediately.
    """

    def dependency(
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db),
    ):
        employee = get_current_employee(token, db)
        if not employee.active or employee.role.role not in [r.value for r in roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your role is not allowed to do this.",
            )
        return employee

    return dependency


def require_roles(*roles: EmployeeRole):
    """
    Build a dependency that admits active employees with one of `roles`.
    """

    allowed_roles = {role.value for role in roles}

    def dependency(
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db),
    ):
        employee = get_current_employee(token, db)
        if not employee.active or employee.role.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only an active admin or manager can do this.",
            )
        return employee

    return dependency
