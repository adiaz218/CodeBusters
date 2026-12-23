"""Pydantic models for out-of-stock alert requests and responses."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class StockAlertCreate(BaseModel):
    """The item an employee is marking as out of stock."""

    item_type: Literal["ingredient", "baked_good"]
    item_id: int


class StockAlertResponse(BaseModel):
    """An out-of-stock alert as shown to users."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    item_type: str
    item_id: int
    item_name: str
    reported_by_name: str
    reported_at: datetime
    resolved_at: datetime | None = None
