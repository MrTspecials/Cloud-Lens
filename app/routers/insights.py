from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..filters import cost_filters
from ..insights import Row, detect_waste
from ..models import CostRecord, User
from ..schemas import InsightSummary, WasteReport

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("/waste", response_model=WasteReport)
def waste_report(
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    filters = cost_filters(user.id, date_from, date_to)
    result = db.execute(
        select(
            CostRecord.usage_date,
            CostRecord.service,
            CostRecord.resource_id,
            CostRecord.project_tag,
            CostRecord.cost,
        ).where(*filters)
    ).all()

    findings = detect_waste([Row(*r) for r in result])
    counts = {sev: sum(1 for f in findings if f["severity"] == sev)
              for sev in ("high", "medium", "low")}
    return WasteReport(
        summary=InsightSummary(total=len(findings), **counts),
        findings=findings,
    )