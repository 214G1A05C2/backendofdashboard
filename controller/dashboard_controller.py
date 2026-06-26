from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from service.dashboard_service import DashboardService

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(
    clinic: str | None = Query(default=None),
    month: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    service = DashboardService()
    return service.get_summary(db, clinic=clinic, month=month)
