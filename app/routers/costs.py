from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..costs_parser import CsvError, parse_cost_csv
from ..database import get_db
from ..deps import get_current_user
from ..models import CostRecord, User
from ..schemas import CostRecordOut, CostSummary, UploadResult
from ..filters import cost_filters

router = APIRouter(prefix="/costs", tags=["costs"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


@router.post("/upload", response_model=UploadResult, status_code=201)
def upload_costs(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file")

    raw = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 5 MB)")

    try:
        rows = parse_cost_csv(raw)
    except CsvError as exc:
        raise HTTPException(status_code=422, detail=exc.errors)

    # One commit for the whole file: either every row is saved or none are
    db.add_all(CostRecord(user_id=user.id, **row) for row in rows)
    db.commit()

    dates = [r["usage_date"] for r in rows]
    return UploadResult(
        filename=file.filename,
        rows_imported=len(rows),
        total_cost=sum(r["cost"] for r in rows),
        date_from=min(dates),
        date_to=max(dates),
    )


@router.get("", response_model=list[CostRecordOut])
def list_costs(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = (
        select(CostRecord)
        .where(CostRecord.user_id == user.id)  # users only see their own data
        .order_by(CostRecord.usage_date.desc(), CostRecord.id.desc())
        .limit(limit)
    )
    return db.scalars(stmt).all()


@router.delete("")
def delete_costs(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    result = db.execute(delete(CostRecord).where(CostRecord.user_id == user.id))
    db.commit()
    return {"deleted": result.rowcount}

@router.get("/summary", response_model=CostSummary)
def cost_summary(
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    filters = cost_filters(user.id, date_from, date_to)

    total, count, first, last = db.execute(
        select(
            func.coalesce(func.sum(CostRecord.cost), 0),
            func.count(),
            func.min(CostRecord.usage_date),
            func.max(CostRecord.usage_date),
        ).where(*filters)
    ).one()

    cost_sum = func.sum(CostRecord.cost)
    by_service = db.execute(
        select(CostRecord.service, cost_sum)
        .where(*filters)
        .group_by(CostRecord.service)
        .order_by(cost_sum.desc())
    ).all()

    by_day = db.execute(
        select(CostRecord.usage_date, cost_sum)
        .where(*filters)
        .group_by(CostRecord.usage_date)
        .order_by(CostRecord.usage_date)
    ).all()

    tag = func.coalesce(CostRecord.project_tag, "untagged")
    by_project = db.execute(
        select(tag, cost_sum).where(*filters).group_by(tag).order_by(cost_sum.desc())
    ).all()

    by_resource = db.execute(
        select(
            CostRecord.resource_id,
            CostRecord.service,
            func.min(CostRecord.project_tag),
            cost_sum,
        )
        .where(*filters)
        .group_by(CostRecord.resource_id, CostRecord.service)
        .order_by(cost_sum.desc())
        .limit(10)
    ).all()

    return CostSummary(
        total_cost=total,
        record_count=count,
        date_from=first,
        date_to=last,
        by_service=[{"service": s, "cost": c} for s, c in by_service],
        by_day=[{"usage_date": d, "cost": c} for d, c in by_day],
        by_project=[{"project_tag": t, "cost": c} for t, c in by_project],
        by_resource=[
            {"resource_id": r, "service": s, "project_tag": t, "cost": c}
            for r, s, t, c in by_resource
        ],
    )