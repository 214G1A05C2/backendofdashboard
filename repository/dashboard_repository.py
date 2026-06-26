from collections import Counter
from calendar import month_abbr
from typing import Any, Dict, List

from sqlalchemy import extract
from sqlalchemy.orm import Session

from repository.models import CallIntent, CallTranscript


REQUEST_GROUPS = {
    "Schedule Appointment": "Appointments",
    "Reschedule Appointment": "Appointments",
    "Cancel Appointment": "Appointments",
    "Modify Appointment": "Appointments",
    "Appointment Confirmation/Inquiry": "Appointments",
    "Medication/Refill Request": "Medication / Refill",
    "Billing/Insurance Question": "Billing / Insurance",
    "Front Desk Request": "Front Desk",
    "General Inquiry": "General Inquiry",
    "General Information Request": "General Information",
    "No User Request (Silent Call)": "Silent Calls",
    "Emergency Request": "Emergency",
}


class DashboardRepository:
    def __init__(self, session: Session):
        self.session = session

    def summary(self, clinic: str | None = None, month: str | None = None) -> Dict[str, Any]:
        query = (
            self.session.query(
                CallTranscript.call_record_id,
                CallTranscript.created_at,
                CallIntent.clinic_name,
                CallIntent.primary_intent,
                CallIntent.secondary_intents,
                CallIntent.needs_human_review,
            )
            .join(CallIntent, CallIntent.transcript_id == CallTranscript.id)
        )

        if clinic and clinic != "All Clinics":
            query = query.filter(CallIntent.clinic_name == clinic)

        month_index = self._resolve_month(month)
        if month_index is not None:
            query = query.filter(extract("month", CallTranscript.created_at) == month_index)

        rows = query.all()

        analyzed_calls = len(rows)
        total_calls = analyzed_calls
        request_counts = Counter()
        clinic_counts = Counter()
        month_counts = Counter()
        raw_intents = Counter()
        review_count = 0

        for row in rows:
            primary = row.primary_intent or "Unknown"
            group = REQUEST_GROUPS.get(primary, "Other")
            request_counts[group] += 1
            raw_intents[primary] += 1
            clinic_counts[row.clinic_name or "Unknown Clinic"] += 1
            if row.created_at:
                month_counts[row.created_at.month] += 1
            if row.needs_human_review:
                review_count += 1

        ordered_groups = [
            "Appointments",
            "Medication / Refill",
            "Billing / Insurance",
            "Front Desk",
            "General Inquiry",
            "General Information",
            "Silent Calls",
            "Emergency",
            "Other",
        ]

        palette = {
            "Appointments": "#3b82f6",
            "Medication / Refill": "#22c55e",
            "Billing / Insurance": "#f59e0b",
            "Front Desk": "#8b5cf6",
            "General Inquiry": "#06b6d4",
            "General Information": "#f97316",
            "Silent Calls": "#ef4444",
            "Emergency": "#dc2626",
            "Other": "#94a3b8",
        }

        request_type_counts = [
            {
                "name": name,
                "value": request_counts.get(name, 0),
                "color": palette[name],
            }
            for name in ordered_groups
            if request_counts.get(name, 0) > 0
        ]

        clinic_breakdown = [
            {"name": name, "value": count}
            for name, count in clinic_counts.most_common()
        ]

        monthly_breakdown = [
            {"month": month_abbr[idx], "value": month_counts.get(idx, 0)}
            for idx in range(1, 13)
        ]

        top_intents = [
            {"name": name, "value": count}
            for name, count in raw_intents.most_common(6)
        ]

        kpis = {
            "total_calls": total_calls,
            "analyzed_calls": analyzed_calls,
            "appointments": request_counts.get("Appointments", 0),
            "front_desk": request_counts.get("Front Desk", 0),
            "silent_calls": request_counts.get("Silent Calls", 0),
            "billing": request_counts.get("Billing / Insurance", 0),
            "medication": request_counts.get("Medication / Refill", 0),
            "review_required": review_count,
        }

        clinics = sorted([name for name in clinic_counts.keys()])

        return {
            "kpis": kpis,
            "request_type_counts": request_type_counts,
            "clinic_breakdown": clinic_breakdown,
            "monthly_breakdown": monthly_breakdown,
            "top_intents": top_intents,
            "clinics": clinics,
        }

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
