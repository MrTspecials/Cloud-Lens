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

class ServiceCost(BaseModel):
    service: str
    cost: Decimal


class DayCost(BaseModel):
    usage_date: date
    cost: Decimal


class ProjectCost(BaseModel):
    project_tag: str
    cost: Decimal

class ResourceCost(BaseModel):
    resource_id: str
    service: str
    project_tag: str | None
    cost: Decimal
class CostSummary(BaseModel):
    total_cost: Decimal
    record_count: int
    date_from: date | None
    date_to: date | None
    by_service: list[ServiceCost]
    by_day: list[DayCost]
    by_project: list[ProjectCost]
    by_resource: list[ResourceCost]

class Insight(BaseModel):
    type: str
    severity: str
    resource_id: str | None
    service: str
    message: str
    cost_impact: Decimal


class InsightSummary(BaseModel):
    total: int
    high: int
    medium: int
    low: int


class WasteReport(BaseModel):
    summary: InsightSummary
    findings: list[Insight]

class ChatRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class ChatResponse(BaseModel):
    answer: str
    ai_available: bool
    sources: list[str]