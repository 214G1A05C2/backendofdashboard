from typing import Any, Dict

from sqlalchemy.orm import Session

from repository.dashboard_repository import DashboardRepository


class DashboardService:
    def get_summary(self, db: Session, clinic: str | None = None, month: str | None = None) -> Dict[str, Any]:
        return DashboardRepository(db).summary(clinic=clinic, month=month)
