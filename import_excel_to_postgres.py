import argparse
import json
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import text

from database import SessionLocal, init_db
from repository.models import CallTranscript
from service.transcript_service import TranscriptService


DEFAULT_WORKBOOK = r"C:\Dash Board\Intent_Analysis_Report.xlsx"


def parse_transcript(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return value.get("conversation") or value.get("transcript") or value.get("messages") or []
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return parsed
            if isinstance(parsed, dict):
                return parsed.get("conversation") or parsed.get("transcript") or parsed.get("messages") or []
        except json.JSONDecodeError:
            return []
    return []


def clear_tables(db):
    db.execute(text("DELETE FROM call_intents"))
    db.execute(text("DELETE FROM call_transcripts"))
    db.commit()


def import_workbook(workbook_path: str, reset: bool = True):
    path = Path(workbook_path)
    if not path.exists():
        raise FileNotFoundError(f"Workbook not found: {path}")

    init_db()
    wb = load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]

    db = SessionLocal()
    inserted = 0
    try:
        if reset:
            clear_tables(db)

        for row in ws.iter_rows(min_row=5, values_only=True):
            call_id = row[0]
            created_at = row[1]
            transcript_value = row[3]

            if call_id is None:
                continue

            transcript_data = parse_transcript(transcript_value)
            if not transcript_data:
                continue

            if isinstance(created_at, str):
                try:
                    created_at = datetime.fromisoformat(created_at)
                except ValueError:
                    created_at = None

            record = CallTranscript(
                call_record_id=int(call_id),
                transcript=transcript_data,
            )
            if isinstance(created_at, datetime):
                record.created_at = created_at

            db.add(record)
            db.flush()
            inserted += 1

        db.commit()

        analyzer = TranscriptService()
        analysis_result = analyzer.analyze_all(db)
        db.commit()

        return {
            "inserted_transcripts": inserted,
            "analysis": analysis_result,
        }
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="Import Excel call data into PostgreSQL.")
    parser.add_argument(
        "--workbook",
        default=DEFAULT_WORKBOOK,
        help="Path to the Intent_Analysis_Report.xlsx file",
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Keep existing rows instead of deleting them first",
    )
    args = parser.parse_args()

    result = import_workbook(args.workbook, reset=not args.no_reset)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
