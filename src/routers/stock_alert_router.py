"""
Out-of-stock alert endpoints.

Employees report items. Managers view the alerts and resolve them.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from constants.employee_roles import EmployeeRole
from database import get_db
from exceptions.stock_alert_exceptions import (
    AlreadyOnOrderError,
    AlreadyOutOfStockError,
    StockAlertNotFoundError,
    StockItemNotFoundError,
)
from repositories.stock_alert_repository import StockAlertRepository
from routers.auth_dependencies import require_role
from stock_alert.stock_alert_model import StockAlertCreate, StockAlertResponse

router = APIRouter(prefix="/stock-alerts", tags=["stock_alerts"])


@router.post(
    "/", response_model=StockAlertResponse, status_code=status.HTTP_201_CREATED
)
def report_out_of_stock(
    data: StockAlertCreate,
    db: Session = Depends(get_db),
    employee=Depends(require_role(EmployeeRole.EMPLOYEE)),
):
    """Mark an ingredient or baked good as out of stock."""
    try:
        return StockAlertRepository(db).create(data, employee.id)
    except StockItemNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AlreadyOutOfStockError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/", response_model=list[StockAlertResponse])
def get_open_alerts(
    db: Session = Depends(get_db),
    _manager=Depends(require_role(EmployeeRole.MANAGER)),
):
    """List all unresolved out-of-stock alerts."""
    return StockAlertRepository(db).list_open()


@router.post("/{alert_id}/order", response_model=StockAlertResponse)
def order_item(
    alert_id: int,
    db: Session = Depends(get_db),
    manager=Depends(require_role(EmployeeRole.MANAGER)),
):
    """Record that the item has been put on order."""
    try:
        return StockAlertRepository(db).mark_ordered(alert_id, manager.id)
    except StockAlertNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AlreadyOnOrderError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{alert_id}/resolve", response_model=StockAlertResponse)
def resolve_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    manager=Depends(require_role(EmployeeRole.MANAGER)),
):
    """Mark an alert as handled, for example after restocking."""
    try:
        return StockAlertRepository(db).resolve(alert_id, manager.id)
    except StockAlertNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
