"""
SQLAlchemy model for out-of-stock alerts.

An alert is separate from an item's `active` flag: an inactive item is
discontinued, while an out-of-stock item is still sold but needs restocking.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    text,
)
from sqlalchemy.orm import relationship

from database import Base

OPEN_ALERT = text("resolved_at IS NULL")


class StockAlertSchema(Base):
    """
    A report that one ingredient or one baked good is out of stock.

    The alert stays open until a manager resolves it.
    """

    __tablename__ = "stock_alert"
    __table_args__ = (
        CheckConstraint(
            "(ingredient_id IS NULL) <> (baked_good_id IS NULL)",
            name="ck_stock_alert_one_item",
        ),
        # At most one open alert per item, even with simultaneous reports.
        Index(
            "uq_stock_alert_open_ingredient",
            "ingredient_id",
            unique=True,
            postgresql_where=OPEN_ALERT,
            sqlite_where=OPEN_ALERT,
        ),
        Index(
            "uq_stock_alert_open_baked_good",
            "baked_good_id",
            unique=True,
            postgresql_where=OPEN_ALERT,
            sqlite_where=OPEN_ALERT,
        ),
    )

    id = Column(Integer, primary_key=True)
    ingredient_id = Column(Integer, ForeignKey("ingredient.id"), nullable=True)
    baked_good_id = Column(Integer, ForeignKey("baked_good.id"), nullable=True)
    reported_by_id = Column(Integer, ForeignKey("employee.id"), nullable=False)
    reported_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    resolved_by_id = Column(Integer, ForeignKey("employee.id"), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    ingredient = relationship("IngredientSchema")
    baked_good = relationship("BakedGoodSchema")
    reported_by = relationship("EmployeeSchema", foreign_keys=[reported_by_id])
    order = relationship("StockOrderSchema", uselist=False)

    @property
    def ordered_at(self):
        """When the item was put on order."""
        return self.order.ordered_at if self.order else None

    @property
    def ordered_by_name(self) -> str | None:
        """Who put the item on order."""
        if not self.order:
            return None
        person = self.order.ordered_by
        return f"{person.first_name} {person.last_name}"

    @property
    def item_type(self) -> str:
        """Which kind of item is out of stock."""
        return "ingredient" if self.ingredient_id is not None else "baked_good"

    @property
    def item_id(self) -> int:
        """ID of the out-of-stock item."""
        if self.ingredient_id is not None:
            return self.ingredient_id
        return self.baked_good_id

    @property
    def item_name(self) -> str:
        """Current name of the out-of-stock item."""
        return (self.ingredient or self.baked_good).name

    @property
    def reported_by_name(self) -> str:
        """Full name of the employee who reported it."""
        return f"{self.reported_by.first_name} {self.reported_by.last_name}"


class StockOrderSchema(Base):
    """Records that an out-of-stock item has been put on order."""

    __tablename__ = "stock_order"

    id = Column(Integer, primary_key=True)
    alert_id = Column(
        Integer, ForeignKey("stock_alert.id"), nullable=False, unique=True
    )
    ordered_by_id = Column(Integer, ForeignKey("employee.id"), nullable=False)
    ordered_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    ordered_by = relationship("EmployeeSchema")
