from datetime import date

from fastapi import HTTPException

from .models import CostRecord


def cost_filters(user_id: int, date_from: date | None, date_to: date | None) -> list:
    """Builds the WHERE conditions: this user's rows, within the optional date range."""
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from must not be after date_to")

    filters = [CostRecord.user_id == user_id]
    if date_from:
        filters.append(CostRecord.usage_date >= date_from)
    if date_to:
        filters.append(CostRecord.usage_date <= date_to)
    return filters