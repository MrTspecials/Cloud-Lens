from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..costs_parser import CsvError, parse_cost_csv
from ..database import get_db
from ..deps import get_current_user
from ..models import CostRecord, User
from ..schemas import CostRecordOut, UploadResult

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