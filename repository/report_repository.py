from typing import Any, Dict, List

from sqlalchemy import extract
from sqlalchemy.orm import Session

from repository.models import CallIntent, CallTranscript


class ReportRepository:
    def __init__(self, session: Session):
        self.session = session

    def intent_analysis_data(
        self,
        clinic: str | None = None,
        month: str | None = None,
    ) -> List[Dict[str, Any]]:
        query = (
            self.session.query(
                CallIntent.call_record_id.label("Call ID"),
                CallTranscript.created_at.label("Date"),
                CallIntent.clinic_name,
                CallIntent.call_transcript,
                CallIntent.primary_intent,
                CallIntent.secondary_intents,
            )
            .join(CallTranscript, CallIntent.transcript_id == CallTranscript.id)
            .order_by(CallIntent.call_record_id)
        )

        if clinic and clinic != "All Clinics":
            query = query.filter(CallIntent.clinic_name == clinic)

        month_index = self._resolve_month(month)
        if month_index is not None:
            query = query.filter(extract("month", CallTranscript.created_at) == month_index)

        rows = []
        for row in query.all():
            rows.append(row._asdict())
        return rows

    def _resolve_month(self, month: str | None) -> int | None:
        if not month or month in {"All Months", "All"}:
            return None

        normalized = month.strip().lower()
        month_lookup = {
            "jan": 1,
            "january": 1,
            "feb": 2,
            "february": 2,
            "mar": 3,
            "march": 3,
            "apr": 4,
            "april": 4,
            "may": 5,
            "jun": 6,
            "june": 6,
            "jul": 7,
            "july": 7,
            "aug": 8,
            "august": 8,
            "sep": 9,
            "sept": 9,
            "september": 9,
            "oct": 10,
            "october": 10,
            "nov": 11,
            "november": 11,
            "dec": 12,
            "december": 12,
        }
        if normalized.isdigit():
            value = int(normalized)
            return value if 1 <= value <= 12 else None
        return month_lookup.get(normalized)
