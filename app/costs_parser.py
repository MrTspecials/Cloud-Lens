import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation

REQUIRED_COLUMNS = ["date", "service", "region", "resource_id", "cost_usd"]
MAX_ERRORS = 5


class CsvError(Exception):
    """Raised when the uploaded file is not a valid cost CSV."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def parse_cost_csv(raw: bytes) -> list[dict]:
    try:
        text = raw.decode("utf-8-sig")  # handles the BOM that Excel adds
    except UnicodeDecodeError:
        raise CsvError(["File must be UTF-8 text"])

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise CsvError(["File is empty"])
    reader.fieldnames = [h.strip().lower() for h in reader.fieldnames]

    missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
    if missing:
        raise CsvError([f"Missing required column(s): {', '.join(missing)}"])

    rows: list[dict] = []
    errors: list[str] = []

    for row in reader:
        line = reader.line_num
        service = (row.get("service") or "").strip()
        region = (row.get("region") or "").strip()
        resource_id = (row.get("resource_id") or "").strip()
        tag = (row.get("project_tag") or "").strip() or None

        try:
            usage_date = date.fromisoformat((row.get("date") or "").strip())
        except ValueError:
            errors.append(f"Line {line}: invalid date (use YYYY-MM-DD)")
            usage_date = None

        try:
            cost = Decimal((row.get("cost_usd") or "").strip())
            if not cost.is_finite():
                raise InvalidOperation
        except InvalidOperation:
            errors.append(f"Line {line}: invalid cost_usd")
            cost = None

        if not service or not resource_id:
            errors.append(f"Line {line}: service and resource_id are required")

        if len(errors) >= MAX_ERRORS:
            errors.append("Too many errors, stopping")
            break

        rows.append(
            {
                "usage_date": usage_date,
                "service": service,
                "region": region,
                "resource_id": resource_id,
                "cost": cost,
                "project_tag": tag,
            }
        )

    if errors:
        raise CsvError(errors)
    if not rows:
        raise CsvError(["File has no data rows"])
    return rows