"""Shared NGO record access: every query is scoped to the current user and this department."""

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.depts import kit
from app.depts.ngo import logic
from app.depts.ngo.schemas import Event, Volunteer
from app.models import DepartmentItem, User

DEPARTMENT = "ngo"
PREFIX = f"/api/d/{DEPARTMENT}"


def all_items(session: Session, user: User, kind: str) -> list[DepartmentItem]:
    return list(
        session.scalars(
            select(DepartmentItem)
            .where(
                DepartmentItem.user_id == user.id,
                DepartmentItem.department_id == DEPARTMENT,
                DepartmentItem.kind == kind,
            )
            .order_by(DepartmentItem.id)
        )
    )


def get_kind(session: Session, user: User, kind: str, item_id: int) -> DepartmentItem:
    item = kit.get_item(session, user, DEPARTMENT, item_id)
    if item.kind != kind:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{kind.capitalize()} not found")
    return item


def unprocessable(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)


def check_own(session: Session, user: User, kind: str, ids: list[int], field: str) -> None:
    own = {v.id for v in all_items(session, user, kind)}
    unknown = [i for i in ids if i not in own]
    if unknown:
        raise unprocessable(f"{field}: not your {kind}s: {unknown}")


def check_volunteers(session: Session, user: User, ids: list[int]) -> None:
    check_own(session, user, "volunteer", ids, "volunteer_ids")


def check_minors(session: Session, user: User, event: Event, ids: list[int]) -> None:
    """Under-18s (by dob on the event's India date) may not join blood camps and need a
    recorded guardian consent for any other event."""
    if not ids:
        return
    wanted = set(ids)
    day = logic.event_day(event)
    for item in all_items(session, user, "volunteer"):
        if item.id not in wanted:
            continue
        volunteer = Volunteer.model_validate(item.data)
        if volunteer.dob is None or logic.age_on(volunteer.dob, day) >= 18:
            continue
        if event.type == "blood_camp":
            raise unprocessable(f"{volunteer.name} is under 18 and cannot join a blood camp")
        if volunteer.guardian_consent_on is None:
            raise unprocessable(f"{volunteer.name} is under 18: record guardian consent first")


def save_data(session: Session, item: DepartmentItem, data: dict[str, Any]) -> None:
    item.data = data
    item.updated_at = func.now()
    session.commit()
    session.refresh(item)


def add_item(
    session: Session, user: User, kind: str, title: str, data: dict[str, Any], body: str = ""
) -> DepartmentItem:
    item = DepartmentItem(
        user_id=user.id,
        department_id=DEPARTMENT,
        kind=kind,
        title=title[:300],
        body=body[:20_000],
        data=data,
    )
    session.add(item)
    return item
