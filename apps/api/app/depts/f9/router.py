"""F9 Business & Project Management: /api/d/f9/...

Records (kit items): client, project, task, invoice, and (M9b) deal, proposal, payment,
business_profile, filing, expense, cash_balance, weekly_review. On top of the kit's CRUD:
- references (project.client_id, task.project_id, invoice.client_id) must point to the
  same user's F9 records; a client or project still referenced cannot be deleted;
- invoice numbers are unique per user;
- exact totals, a kanban board per project and a money summary;
- one business_profile, one filing per (obligation, period), one review per week;
- the professional endpoints in `ops.py` (pipeline, GST, receivables, cash, compliance).

Marking an invoice "sent" only changes its status: nothing is emailed (that will come
later through Approvals).
"""

from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.deps import CurrentUser, DbSession
from app.depts import kit
from app.depts.f9 import clock, logic, ops, store
from app.depts.f9.schemas import (
    KINDS,
    F9Board,
    F9InvoiceTotals,
    F9Summary,
    Invoice,
    Project,
    Task,
)
from app.models import DepartmentItem, User

DEPARTMENT = store.DEPARTMENT
PREFIX = store.PREFIX

# kind -> (field, kind it must point to)
REFERENCES: dict[str, tuple[str, str]] = {
    "project": ("client_id", "client"),
    "task": ("project_id", "project"),
    "invoice": ("client_id", "client"),
    "deal": ("client_id", "client"),
    "proposal": ("deal_id", "deal"),
    "payment": ("invoice_id", "invoice"),
}
# kind -> kinds whose field points at it (blocks deleting it)
DEPENDENTS: dict[str, list[tuple[str, str]]] = {
    "client": [("project", "client_id"), ("invoice", "client_id"), ("deal", "client_id")],
    "project": [("task", "project_id")],
    "deal": [("proposal", "deal_id")],
    "invoice": [("payment", "invoice_id")],
}
# kind -> data fields that must be unique per user (empty tuple = only one record)
UNIQUE: dict[str, tuple[str, ...]] = {
    "business_profile": (),
    "filing": ("obligation", "period"),
    "weekly_review": ("week_start",),
}


def _find(session: Session, user: User, kind: str, item_id: int) -> DepartmentItem | None:
    return store.find(session, user, kind, item_id)


def _all(session: Session, user: User, kind: str) -> list[DepartmentItem]:
    return store.all_of(session, user, kind)


def _check_record(
    session: Session,
    user: User,
    kind: Any,
    data: Any,
    previous: dict[str, Any] | None,
    item_id: int | None,
) -> None:
    """Validate the data and reject references to records that are not this user's F9
    records. Unknown kinds and non-object data are left for the kit's own 422."""
    model = KINDS.get(kind) if isinstance(kind, str) else None
    if model is None or not isinstance(data, dict):
        return
    try:
        parsed = model.model_validate(data)
    except ValidationError as error:
        # Raised here (not by the kit) so Decimal limits in the error context stay JSON-safe.
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            error.errors(include_url=False, include_context=False, include_input=False),
        ) from error
    if kind in REFERENCES:
        field, target = REFERENCES[kind]
        value = getattr(parsed, field)
        changed = previous is None or value != previous.get(field)
        if changed and _find(session, user, target, value) is None:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"{field}: no such {target} in F9"
            )
    if isinstance(parsed, Invoice) and (previous is None or parsed.number != previous["number"]):
        clash = session.scalar(
            select(func.count())
            .select_from(DepartmentItem)
            .where(
                DepartmentItem.user_id == user.id,
                DepartmentItem.department_id == DEPARTMENT,
                DepartmentItem.kind == "invoice",
                DepartmentItem.data["number"].astext == parsed.number,
                DepartmentItem.id != (item_id or 0),
            )
        )
        if clash:
            raise HTTPException(
                status.HTTP_409_CONFLICT, f"Invoice number {parsed.number} is already used"
            )
    if kind in UNIQUE:
        fields = UNIQUE[kind]
        dumped = parsed.model_dump(mode="json")
        for other in _all(session, user, kind):
            if other.id != item_id and all(other.data.get(f) == dumped[f] for f in fields):
                what = ", ".join(f"{f} {dumped[f]}" for f in fields) or "one allowed"
                raise HTTPException(status.HTTP_409_CONFLICT, f"A {kind} already exists ({what})")


def _check_delete(session: Session, user: User, item: DepartmentItem) -> None:
    for kind, field in DEPENDENTS.get(item.kind, []):
        count = session.scalar(
            select(func.count())
            .select_from(DepartmentItem)
            .where(
                DepartmentItem.user_id == user.id,
                DepartmentItem.department_id == DEPARTMENT,
                DepartmentItem.kind == kind,
                DepartmentItem.data[field].as_integer() == item.id,
            )
        )
        if count:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"This {item.kind} still has {count} {kind}(s); delete or move them first",
            )


async def _json_body(request: Request) -> Any:
    if request.method not in {"POST", "PATCH"}:
        return None
    try:
        return await request.json()  # cached by Starlette; the endpoint parses it again
    except ValueError:
        return None


def _guard(
    request: Request,
    body: Annotated[Any, Depends(_json_body)],
    session: DbSession,
    user: CurrentUser,
) -> None:
    """Runs before the kit's item endpoints: same-user references and safe deletes."""
    path = getattr(request.scope.get("route"), "path", "")
    if path == f"{PREFIX}/items" and request.method == "POST" and isinstance(body, dict):
        _check_record(session, user, body.get("kind"), body.get("data"), None, None)
        return
    if path != f"{PREFIX}/items/{{item_id}}":
        return
    try:
        item_id = int(request.path_params["item_id"])
    except (KeyError, ValueError):
        return
    item = kit.get_item(session, user, DEPARTMENT, item_id) if item_id > 0 else None
    if item is None:
        return
    if request.method == "PATCH" and isinstance(body, dict) and isinstance(body.get("data"), dict):
        merged = {**item.data, **body["data"]}
        _check_record(session, user, item.kind, merged, item.data, item.id)
    elif request.method == "DELETE":
        _check_delete(session, user, item)


def _get_kind(session: Session, user: User, kind: str, item_id: int) -> DepartmentItem:
    return store.get_kind(session, user, kind, item_id)


items = kit.items_router(DEPARTMENT, KINDS)


@items.get("/invoices/{invoice_id}/totals", name="f9_invoice_totals")
def invoice_totals(invoice_id: int, session: DbSession, user: CurrentUser) -> F9InvoiceTotals:
    item = _get_kind(session, user, "invoice", invoice_id)
    invoice = Invoice.model_validate(item.data)
    books = store.books(session, user)
    amounts = books.amounts(invoice)
    return F9InvoiceTotals(
        invoice_id=item.id,
        number=invoice.number,
        invoice_status=invoice.invoice_status,
        lines=amounts.lines,
        subtotal=amounts.subtotal,
        tax_percent=invoice.tax_percent,
        tax=amounts.tax,
        total=amounts.total,
        gst_rate=invoice.gst_rate,
        supply_type=books.supply(invoice) if invoice.gst_rate is not None else None,
        cgst=amounts.cgst,
        sgst=amounts.sgst,
        igst=amounts.igst,
        currency=invoice.currency,
        due_on=books.due_on(invoice),
        settled=books.settled(item.id),
        balance=books.balance(item.id) if invoice.invoice_status != "draft" else amounts.total,
    )


@items.get("/projects/{project_id}/board", name="f9_project_board")
def project_board(project_id: int, session: DbSession, user: CurrentUser) -> F9Board:
    project = _get_kind(session, user, "project", project_id)
    client = _find(session, user, "client", Project.model_validate(project.data).client_id)
    columns: dict[str, list[kit.ItemOut]] = {"todo": [], "doing": [], "done": []}
    for task in _all(session, user, "task"):
        parsed = Task.model_validate(task.data)
        if parsed.project_id == project.id:
            columns[parsed.column].append(kit.ItemOut.model_validate(task))
    return F9Board(
        project=kit.ItemOut.model_validate(project),
        client=kit.ItemOut.model_validate(client) if client else None,
        todo=columns["todo"],
        doing=columns["doing"],
        done=columns["done"],
    )


@items.get("/summary", name="f9_summary")
def summary(session: DbSession, user: CurrentUser) -> F9Summary:
    today = clock.today()
    projects = [Project.model_validate(p.data) for p in _all(session, user, "project")]
    books = store.books(session, user)
    invoices = list(books.invoices.values())
    sent = [i for i, inv in books.invoices.items() if inv.invoice_status == "sent"]
    owed, owed_count = sum((books.balance(i) for i in sent), Decimal("0.00")), len(sent)
    paid, paid_count = logic.paid_in_month(invoices, today, books.total_inr)
    return F9Summary(
        active_projects=sum(1 for p in projects if p.status == "active"),
        outstanding=owed,
        outstanding_invoices=owed_count,
        paid_this_month=paid,
        paid_invoices_this_month=paid_count,
        month=today.strftime("%Y-%m"),
    )


router = APIRouter(dependencies=[Depends(_guard)])
router.include_router(items)
router.include_router(ops.router)
