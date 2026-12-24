"""
Automatically log records that are added, changed or deleted.

A middleware remembers who sent the request, and a SQLAlchemy hook writes the
log entry in the same transaction as the change itself.
"""

from contextvars import ContextVar

from jose import JWTError, jwt  # type: ignore
from sqlalchemy import event, inspect, insert, select
from sqlalchemy.orm import Session

from activity_log.activity_log_schema import ActivityLogSchema
from baked_good.baked_good_schema import BakedGoodSchema
from config import settings
from customer.customer_schema import CustomerSchema
from drink_recipe.drink_recipe_schema import DrinkRecipeSchema
from employee.employee_schema import EmployeeSchema
from ingredient.ingredient_schema import IngredientSchema
from promotion.promotion_schema import PromotionSchema
from vendor.vendor_schema import Vendor

TRACKED = {
    BakedGoodSchema: "baked good",
    CustomerSchema: "customer",
    DrinkRecipeSchema: "drink",
    EmployeeSchema: "employee",
    IngredientSchema: "ingredient",
    PromotionSchema: "promotion",
    Vendor: "vendor",
}

current_employee_id: ContextVar[int | None] = ContextVar(
    "current_employee_id", default=None
)


class ActorMiddleware:  # pylint: disable=too-few-public-methods
    """Read the employee ID from the request's token, if it has a valid one."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        employee_id = None
        if scope["type"] == "http":
            header = dict(scope["headers"]).get(b"authorization", b"").decode("latin-1")
            scheme, _, token = header.partition(" ")
            if scheme.lower() == "bearer":
                try:
                    employee_id = jwt.decode(
                        token,
                        settings.JWT_SECRET_KEY,
                        algorithms=[settings.JWT_ALGORITHM],
                    ).get("employee_id")
                except JWTError:
                    pass

        reset = current_employee_id.set(employee_id)
        try:
            await self.app(scope, receive, send)
        finally:
            current_employee_id.reset(reset)


def employee_name(session: Session, employee_id: int | None) -> str:
    """Full name of an employee, for copying into a log entry."""
    if employee_id is None:
        return "Not signed in"
    table = EmployeeSchema.__table__
    row = session.connection().execute(
        select(table.c.first_name, table.c.last_name).where(table.c.id == employee_id)
    ).first()
    return f"{row.first_name} {row.last_name}" if row else "Unknown employee"


def _item_name(record) -> str:
    if isinstance(record, CustomerSchema):
        return f"{record.first_name} {record.last_name or ''}".strip()
    if isinstance(record, EmployeeSchema):
        return f"{record.first_name} {record.last_name}"
    if isinstance(record, PromotionSchema):
        return record.promo_code
    return record.name


def _show(value) -> str:
    value = getattr(value, "value", value)
    return "blank" if value is None else str(value)


def _changes(record) -> list[str]:
    """Describe each column (and allergen list) that differs from before."""
    state = inspect(record)
    changes = []
    for column in state.mapper.column_attrs:
        history = state.attrs[column.key].history
        if history.added and history.deleted and history.added[0] != history.deleted[0]:
            label = column.key.replace("_", " ")
            changes.append(
                f"{label}: {_show(history.deleted[0])} -> {_show(history.added[0])}"
            )
    if isinstance(record, IngredientSchema):
        history = state.attrs.allergens.history
        added = {a.name for a in history.added or []}
        removed = {a.name for a in history.deleted or []}
        if added - removed:
            changes.append("allergens added: " + ", ".join(sorted(added - removed)))
        if removed - added:
            changes.append("allergens removed: " + ", ".join(sorted(removed - added)))
    return changes


@event.listens_for(Session, "after_flush")
def log_changes(session, _flush_context):
    """Write a log entry for every tracked record in this flush."""
    created = session.info.setdefault("created", set())
    entries = []

    for record in session.new:
        if type(record) in TRACKED:
            created.add(record)
            entries.append(("Added", record, ""))

    for record in session.dirty:
        # Follow-up saves while creating a record are part of "Added".
        if type(record) not in TRACKED or record in created:
            continue
        changes = _changes(record)
        if not changes:
            continue
        action = "Updated"
        history = inspect(record).attrs.active.history
        if history.added and history.deleted:
            action = "Reactivated" if history.added[0] else "Deactivated"
        entries.append((action, record, "; ".join(changes)))

    for record in session.deleted:
        if type(record) in TRACKED:
            entries.append(("Deleted", record, ""))

    if not entries:
        return
    employee_id = current_employee_id.get()
    name = employee_name(session, employee_id)
    session.connection().execute(
        insert(ActivityLogSchema.__table__),
        [
            {
                "employee_id": employee_id,
                "employee_name": name,
                "action": action,
                "item_type": TRACKED[type(record)],
                "item_name": _item_name(record),
                "details": details,
            }
            for action, record, details in entries
        ],
    )


@event.listens_for(Session, "after_commit")
@event.listens_for(Session, "after_rollback")
def forget_created(session):
    """The transaction is over, so later saves count as updates."""
    session.info.pop("created", None)
