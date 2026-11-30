from fastapi import APIRouter
from sqlalchemy import select

from app.deps import DbSession
from app.depts import discover
from app.models import Department
from app.schemas import DepartmentOut

router = APIRouter(prefix="/api/departments", tags=["departments"])


@router.get("")
def list_departments(session: DbSession) -> list[DepartmentOut]:
    stmt = select(Department).order_by(Department.sort_order)
    # UPSC predates the department kit and has its own screen at /upsc.
    workspaces = {department_id for department_id, _ in discover()} | {"upsc"}
    return [
        DepartmentOut.model_validate(d).model_copy(update={"has_workspace": d.id in workspaces})
        for d in session.scalars(stmt)
    ]
