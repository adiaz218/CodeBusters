"""Database operations for out-of-stock alerts."""

from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from baked_good.baked_good_schema import BakedGoodSchema
from exceptions.stock_alert_exceptions import (
    AlreadyOutOfStockError,
    StockAlertNotFoundError,
    StockItemNotFoundError,
)
from ingredient.ingredient_schema import IngredientSchema
from stock_alert.stock_alert_model import StockAlertCreate
from stock_alert.stock_alert_schema import StockAlertSchema

ITEM_SCHEMAS = {"ingredient": IngredientSchema, "baked_good": BakedGoodSchema}


class StockAlertRepository:
    """Creates, lists and resolves out-of-stock alerts."""

    def __init__(self, db: Session):
        self.db = db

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

    def resolve(self, alert_id: int, employee_id: int) -> StockAlertSchema:
        """Close an open alert once the item has been restocked."""
        alert = self.db.get(StockAlertSchema, alert_id)
        if alert is None or alert.resolved_at is not None:
            raise StockAlertNotFoundError(alert_id)

        alert.resolved_at = datetime.now(timezone.utc)
        alert.resolved_by_id = employee_id
        self.db.commit()
        self.db.refresh(alert)
        return alert
