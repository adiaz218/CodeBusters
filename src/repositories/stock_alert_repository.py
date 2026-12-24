"""Database operations for out-of-stock alerts."""

from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from activity_log.activity_log_schema import ActivityLogSchema
from activity_log.tracking import employee_name
from baked_good.baked_good_schema import BakedGoodSchema
from exceptions.stock_alert_exceptions import (
    AlreadyOnOrderError,
    AlreadyOutOfStockError,
    StockAlertNotFoundError,
    StockItemNotFoundError,
)
from ingredient.ingredient_schema import IngredientSchema
from stock_alert.stock_alert_model import StockAlertCreate
from stock_alert.stock_alert_schema import StockAlertSchema, StockOrderSchema

ITEM_SCHEMAS = {"ingredient": IngredientSchema, "baked_good": BakedGoodSchema}


class StockAlertRepository:
    """Creates, lists and resolves out-of-stock alerts."""

    def __init__(self, db: Session):
        self.db = db

    def _log(self, action: str, item_type: str, name: str, employee_id: int):
        self.db.add(
            ActivityLogSchema(
                employee_id=employee_id,
                employee_name=employee_name(self.db, employee_id),
                action=action,
                item_type=item_type.replace("_", " "),
                item_name=name,
            )
        )

    def _get_open(self, alert_id: int) -> StockAlertSchema:
        alert = self.db.get(StockAlertSchema, alert_id)
        if alert is None or alert.resolved_at is not None:
            raise StockAlertNotFoundError(alert_id)
        return alert

    def create(self, data: StockAlertCreate, employee_id: int) -> StockAlertSchema:
        """Mark an active ingredient or baked good as out of stock."""
        item = self.db.get(ITEM_SCHEMAS[data.item_type], data.item_id)
        if item is None or not item.active:
            raise StockItemNotFoundError(data.item_type, data.item_id)

        alert = StockAlertSchema(
            reported_by_id=employee_id,
            **{f"{data.item_type}_id": data.item_id},
        )
        self.db.add(alert)
        try:
            self._log("Marked out of stock", data.item_type, item.name, employee_id)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AlreadyOutOfStockError(data.item_type, data.item_id) from exc

        self.db.refresh(alert)
        return alert

    def list_open(self) -> list[StockAlertSchema]:
        """Return unresolved alerts, oldest first."""
        return (
            self.db.query(StockAlertSchema)
            .filter(StockAlertSchema.resolved_at.is_(None))
            .order_by(StockAlertSchema.reported_at, StockAlertSchema.id)
            .all()
        )

    def mark_ordered(self, alert_id: int, employee_id: int) -> StockAlertSchema:
        """Record that an out-of-stock item has been put on order."""
        alert = self._get_open(alert_id)
        if alert.order is not None:
            raise AlreadyOnOrderError(alert_id)

        alert.order = StockOrderSchema(ordered_by_id=employee_id)
        self._log("Put on order", alert.item_type, alert.item_name, employee_id)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AlreadyOnOrderError(alert_id) from exc

        self.db.refresh(alert)
        return alert

    def resolve(self, alert_id: int, employee_id: int) -> StockAlertSchema:
        """Close an open alert once the item has been restocked."""
        alert = self._get_open(alert_id)
        alert.resolved_at = datetime.now(timezone.utc)
        alert.resolved_by_id = employee_id
        self._log("Marked restocked", alert.item_type, alert.item_name, employee_id)
        self.db.commit()
        self.db.refresh(alert)
        return alert
