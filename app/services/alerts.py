from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, contains_eager

from app.models import AlertDismissal, Item, Loan, User, utc_now
from app.services import loans as loans_service
from app.services.errors import ServiceError


def _active_alerts_query(db: Session):
    """Issued, past due, and with no dismissal row for THIS loan."""
    return (db.query(Loan)
            .outerjoin(AlertDismissal, AlertDismissal.loan_id == Loan.id)
            .filter(Loan.status == "issued",
                    Loan.due_at < utc_now(),
                    AlertDismissal.id.is_(None)))


def count_active_alerts(db: Session) -> int:
    return _active_alerts_query(db).count()


def list_active_alerts(db: Session):
    return (_active_alerts_query(db)
            .join(Item, Loan.item_id == Item.id)
            .join(User, Loan.borrower_id == User.id)
            .options(contains_eager(Loan.item), contains_eager(Loan.borrower))
            .order_by(Loan.due_at.asc())          # longest overdue first
            .all())


def dismiss_alert(db: Session, loan_id: int, librarian: User) -> None:
    loan = loans_service.get_loan_or_404(db, loan_id)
    if loan.status != "issued" or loan.due_at is None or loan.due_at >= utc_now():
        raise ServiceError("This loan is not overdue, so there is no alert to dismiss.", 409)
    if loan.alert_dismissal is not None:
        raise ServiceError("The alert for this loan was already dismissed.", 409)
    db.add(AlertDismissal(loan_id=loan.id, dismissed_by_id=librarian.id))
    try:
        db.commit()
    except IntegrityError:     # two librarians clicked at once; the unique column caught it
        db.rollback()
        raise ServiceError("The alert for this loan was already dismissed.", 409)