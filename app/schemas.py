from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UploadResult(BaseModel):
    filename: str
    rows_imported: int
    total_cost: Decimal
    date_from: date
    date_to: date


class CostRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usage_date: date
    service: str
    region: str
    resource_id: str
    cost: Decimal
    project_tag: str | None