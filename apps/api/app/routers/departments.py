from fastapi import APIRouter
from sqlalchemy import select

from app.deps import DbSession
from app.models import Department
from app.schemas import DepartmentOut

router = APIRouter(prefix="/api/departments", tags=["departments"])


@router.get("")
def list_departments(session: DbSession) -> list[DepartmentOut]:
    stmt = select(Department).order_by(Department.sort_order)
    return [DepartmentOut.model_validate(d) for d in session.scalars(stmt)]
