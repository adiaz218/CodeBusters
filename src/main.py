"""
FastAPI application entry point.

Initializes the API, seeds required database values, and registers all routers.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from activity_log.tracking import ActorMiddleware
from constants.drink_types import DrinkType
from constants.employee_roles import EmployeeRole
from database import SessionLocal, create_db
from drink_recipe.drink_type_schema import DrinkTypeSchema
from employee.employee_role_schema import EmployeeRoleSchema
from health.health_router import router as health_router
from routers.activity_log_router import router as activity_log_router
from routers.baked_good_router import router as baked_good_router
from routers.customer_router import router as customer_router
from routers.drink_recipe_router import router as drink_recipe_router
from routers.employee_router import router as employee_router
from routers.ingredient_router import router as ingredient_router
from routers.promotion_router import router as promotion_router
from routers.secure_login_router import router as secure_login_router
from routers.stock_alert_router import router as stock_alert_router
from routers.vendor_router import router as vendor_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """
    Application startup and shutdown lifecycle handler.

    Seeds initial drink type and employee role data and ensures
    database tables exist.
    """
    # --- Startup logic ---
    db = SessionLocal()
    create_db()

    try:
        for drink_type in DrinkType:
            existing = (
                db.query(DrinkTypeSchema).filter_by(
                    name=drink_type.value).first()
            )

            if not existing:
                db.add(DrinkTypeSchema(name=drink_type.value))

        for role in EmployeeRole:
            existing = db.query(EmployeeRoleSchema).filter_by(
                role=role.value).first()

            if not existing:
                db.add(EmployeeRoleSchema(role=role.value))

        db.commit()

    finally:
        db.close()

    # Yield control to the application
    yield

    # --- Shutdown logic ---
    # e.g., close global resources, flush logs, etc.


app = FastAPI(lifespan=lifespan)
app.add_middleware(ActorMiddleware)


@app.get("/")
def root():
    """
    Serve the cafe frontend.
    """
    return FileResponse(Path(__file__).with_name("cafe-frontend.html"))


app.include_router(health_router)
app.include_router(drink_recipe_router)
app.include_router(vendor_router)
app.include_router(baked_good_router)
app.include_router(ingredient_router)
app.include_router(customer_router)
app.include_router(employee_router)
app.include_router(promotion_router)
app.include_router(secure_login_router)
app.include_router(stock_alert_router)
app.include_router(activity_log_router)
