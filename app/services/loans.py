from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Loan, LoanEvent, User, utc_now
from app.services import items as items_service
from app.services.errors import ServiceError

DEFAULT_LOAN_DAYS = 7
MAX_LOAN_DAYS = 60

# The ONLY allowed moves. Anything else is rejected with an explanation.
ALLOWED_MOVES = {
    "requested": ["issued"],
    "issued": ["returned", "lost"],
    "returned": [],
    "lost": [],
}

OPEN_LOAN_MESSAGE = ("This item already has an open loan (requested or issued), "
                     "so it cannot be requested or issued on another loan.")


def _add_event(db: Session, loan: Loan, actor: User, event_type: str, note: str | None = None):
    """History is only ever added to, never changed."""
    note = (note or "").strip() or None
    db.add(LoanEvent(loan_id=loan.id, actor_id=actor.id, event_type=event_type, note=note))


def _check_move(loan: Loan, new_status: str):
    if new_status not in ALLOWED_MOVES[loan.status]:
        allowed = ", ".join(ALLOWED_MOVES[loan.status]) or "none, this loan is finished"
        raise ServiceError(
            f"This loan is '{loan.status}', so it cannot be changed to '{new_status}'. "
            f"Allowed next steps: {allowed}.", 409)


def _days(days: int | None) -> int:
    if days is None:
        return DEFAULT_LOAN_DAYS
    if not 1 <= days <= MAX_LOAN_DAYS:
        raise ServiceError(f"Loan length must be between 1 and {MAX_LOAN_DAYS} days.")
    return days


def get_loan_or_404(db: Session, loan_id: int, lock: bool = False) -> Loan:
    query = db.query(Loan).filter(Loan.id == loan_id)
    if lock:
        # Locks the row until we commit, so two clicks cannot both act on the same loan.
        query = query.with_for_update()
    loan = query.first()
    if loan is None:
        raise ServiceError("That loan does not exist.", 404)
    return loan


def _check_item_can_be_loaned(db: Session, item):
    if item.is_archived:
        raise ServiceError("This item is archived and cannot be loaned.", 409)
    if items_service.lost_item_ids(db, [item]):
        raise ServiceError("This item was marked lost and cannot be loaned.", 409)
    if items_service.open_loans_by_item(db, [item]):
        raise ServiceError(OPEN_LOAN_MESSAGE, 409)


def _insert_loan(db: Session, loan: Loan):
    db.add(loan)
    try:
        db.flush()
    except IntegrityError:
        # The database index caught a second open loan (e.g. two simultaneous requests).
        db.rollback()
        raise ServiceError(OPEN_LOAN_MESSAGE, 409)


def request_item(db: Session, item_id: int, user: User) -> Loan:
    item = items_service.get_item_or_404(db, item_id)
    _check_item_can_be_loaned(db, item)
    loan = Loan(item_id=item.id, borrower_id=user.id, status="requested")
    _insert_loan(db, loan)
    _add_event(db, loan, user, "requested")
    db.commit()
    return loan


def lend_directly(db: Session, item_id: int, borrower_id: int, librarian: User,
                  days: int | None, note: str | None) -> Loan:
    item = items_service.get_item_or_404(db, item_id)
    borrower = db.get(User, borrower_id)
    if borrower is None:
        raise ServiceError("Please choose a borrower.")
    _check_item_can_be_loaned(db, item)
    now = utc_now()
    loan = Loan(item_id=item.id, borrower_id=borrower.id, status="issued",
                requested_at=now, issued_at=now, due_at=now + timedelta(days=_days(days)))
    _insert_loan(db, loan)
    _add_event(db, loan, librarian, "requested", "Loan created directly by a librarian")
    _add_event(db, loan, librarian, "issued", note)
    db.commit()
    return loan


def issue_loan(db: Session, loan_id: int, librarian: User, days: int | None, note: str | None) -> Loan:
    loan = get_loan_or_404(db, loan_id, lock=True)
    _check_move(loan, "issued")
    now = utc_now()
    loan.status = "issued"
    loan.issued_at = now
    loan.due_at = now + timedelta(days=_days(days))
    _add_event(db, loan, librarian, "issued", note)
    db.commit()
    return loan


def return_loan(db: Session, loan_id: int, librarian: User, note: str | None) -> Loan:
    loan = get_loan_or_404(db, loan_id, lock=True)
    _check_move(loan, "returned")
    loan.status = "returned"
    loan.returned_at = utc_now()
    _add_event(db, loan, librarian, "returned", note)
    db.commit()
    return loan


def mark_lost(db: Session, loan_id: int, librarian: User, note: str | None) -> Loan:
    loan = get_loan_or_404(db, loan_id, lock=True)
    _check_move(loan, "lost")
    loan.status = "lost"
    loan.lost_at = utc_now()
    _add_event(db, loan, librarian, "lost", note)
    db.commit()
    return loan


def loans_for_user(db: Session, user: User):
    return (db.query(Loan).filter(Loan.borrower_id == user.id)
            .order_by(Loan.requested_at.desc()).all())


def list_members(db: Session):
    return db.query(User).filter(User.role == "member").order_by(User.name).all()