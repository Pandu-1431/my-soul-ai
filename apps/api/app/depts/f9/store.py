"""Loading one user's F9 records (always scoped to the user and the f9 department)."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.depts.f9.books import Books
from app.depts.f9.schemas import BusinessProfile, Client, Invoice, Payment
from app.models import DepartmentItem, User

DEPARTMENT = "f9"
PREFIX = f"/api/d/{DEPARTMENT}"


def find(session: Session, user: User, kind: str, item_id: int) -> DepartmentItem | None:
    return session.scalar(
        select(DepartmentItem).where(
            DepartmentItem.id == item_id,
            DepartmentItem.user_id == user.id,
            DepartmentItem.department_id == DEPARTMENT,
            DepartmentItem.kind == kind,
        )
    )


def all_of(session: Session, user: User, kind: str) -> list[DepartmentItem]:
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
    item = find(session, user, kind, item_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{kind.capitalize()} not found")
    return item


def profile(session: Session, user: User) -> BusinessProfile:
    """The single business_profile record, or the defaults (state 37, monthly GST)."""
    rows = all_of(session, user, "business_profile")
    return BusinessProfile.model_validate(rows[0].data) if rows else BusinessProfile()


def books(session: Session, user: User) -> Books:
    payments: dict[int, list[Payment]] = {}
    for row in all_of(session, user, "payment"):
        payment = Payment.model_validate(row.data)
        payments.setdefault(payment.invoice_id, []).append(payment)
    return Books(
        profile=profile(session, user),
        clients={r.id: Client.model_validate(r.data) for r in all_of(session, user, "client")},
        invoices={r.id: Invoice.model_validate(r.data) for r in all_of(session, user, "invoice")},
        payments=payments,
    )


def names(session: Session, user: User, kind: str) -> dict[int, str]:
    return {r.id: r.title for r in all_of(session, user, kind)}
