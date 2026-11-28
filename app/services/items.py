from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Item, Loan, User
from app.services.errors import ServiceError

OPEN_STATUSES = ("requested", "issued")


def get_item_or_404(db: Session, item_id: int) -> Item:
    item = db.get(Item, item_id)
    if item is None:
        raise ServiceError("That item does not exist.", 404)
    return item


def list_items(db: Session, view: str, user: User):
    """view: 'all' (not archived), 'mine' (items I'm custodian of), 'archived'."""
    query = db.query(Item)
    if view == "archived":
        query = query.filter(Item.is_archived.is_(True))
    else:
        query = query.filter(Item.is_archived.is_(False))
    if view == "mine":
        query = query.filter(Item.custodians.any(User.id == user.id))
    return query.order_by(Item.title).all()


def open_loans_by_item(db: Session, items):
    """One query: {item_id: open loan} for the given items (at most one each)."""
    ids = [item.id for item in items]
    if not ids:
        return {}
    loans = (db.query(Loan)
             .filter(Loan.item_id.in_(ids), Loan.status.in_(OPEN_STATUSES))
             .all())
    return {loan.item_id: loan for loan in loans}


def _clean(title: str, category: str, code: str):
    title, category, code = title.strip(), category.strip(), code.strip().upper()
    if not title or not category or not code:
        raise ServiceError("Title, category and code are all required.")
    return title, category, code


def _code_taken(db: Session, code: str, exclude_id: int | None = None) -> bool:
    query = db.query(Item).filter(Item.code == code)
    if exclude_id is not None:
        query = query.filter(Item.id != exclude_id)
    return query.first() is not None


def create_item(db: Session, title: str, category: str, code: str) -> Item:
    title, category, code = _clean(title, category, code)
    if _code_taken(db, code):
        raise ServiceError(f"An item with code '{code}' already exists.")
    item = Item(title=title, category=category, code=code)
    db.add(item)
    try:
        db.commit()
    except IntegrityError:  # two people saved the same code at the same moment
        db.rollback()
        raise ServiceError(f"An item with code '{code}' already exists.")
    return item


def update_item(db: Session, item: Item, title: str, category: str, code: str) -> Item:
    title, category, code = _clean(title, category, code)
    if _code_taken(db, code, exclude_id=item.id):
        raise ServiceError(f"An item with code '{code}' already exists.")
    item.title, item.category, item.code = title, category, code
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ServiceError(f"An item with code '{code}' already exists.")
    return item


def archive_item(db: Session, item: Item) -> None:
    if item.is_archived:
        raise ServiceError("This item is already archived.")
    has_open_loan = (db.query(Loan)
                     .filter(Loan.item_id == item.id, Loan.status.in_(OPEN_STATUSES))
                     .first() is not None)
    if has_open_loan:
        raise ServiceError("This item has an open loan (requested or issued). "
                           "Resolve the loan before archiving the item.")
    item.is_archived = True
    db.commit()


def restore_item(db: Session, item: Item) -> None:
    if not item.is_archived:
        raise ServiceError("This item is not archived, so it cannot be restored.")
    item.is_archived = False
    db.commit()

def lost_item_ids(db: Session, items):
    """IDs of the given items that have a loan marked lost."""
    ids = [item.id for item in items]
    if not ids:
        return set()
    rows = (db.query(Loan.item_id)
            .filter(Loan.item_id.in_(ids), Loan.status == "lost")
            .distinct().all())
    return {row[0] for row in rows}

def list_librarians(db: Session):
    return db.query(User).filter(User.role == "librarian").order_by(User.name).all()


def add_custodian(db: Session, item: Item, user_id: int) -> None:
    user = db.get(User, user_id)
    if user is None or user.role != "librarian":
        raise ServiceError("Only librarians can be custodians.")
    if user in item.custodians:
        raise ServiceError(f"{user.name} is already a custodian of this item.")
    item.custodians.append(user)
    db.commit()


def remove_custodian(db: Session, item: Item, user_id: int) -> None:
    user = db.get(User, user_id)
    if user is None or user not in item.custodians:
        raise ServiceError("That librarian is not a custodian of this item.")
    item.custodians.remove(user)
    db.commit()