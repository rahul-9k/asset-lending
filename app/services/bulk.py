import csv
import io

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, contains_eager

from app.models import Item, Loan, User
from app.services import loans as loans_service
from app.services.errors import ServiceError

MAX_BYTES = 1_000_000   # 1 MB upload limit
MAX_ROWS = 1000
REQUIRED_COLUMNS = ["title", "category", "code"]


# ---------- Bulk return ----------

def bulk_return(db: Session, loan_ids: list[int], librarian: User, note: str | None):
    """Returns each loan on its own, so one failure never blocks the others."""
    ids = list(dict.fromkeys(loan_ids))      # drop duplicates, keep order
    if not ids:
        raise ServiceError("Select at least one loan.")
    report = []
    for loan_id in ids:
        try:
            loan = loans_service.return_loan(db, loan_id, librarian, note)  # commits itself
            report.append({"loan_id": loan_id, "ok": True,
                           "message": f"Returned '{loan.item.title}'."})
        except ServiceError as e:
            db.rollback()                    # release the row lock before the next loan
            report.append({"loan_id": loan_id, "ok": False, "message": e.message})
    return report


# ---------- CSV import of catalogue items ----------

def import_items(db: Session, raw: bytes):
    if len(raw) > MAX_BYTES:
        raise ServiceError("The file is too large (limit 1 MB).")
    try:
        text = raw.decode("utf-8-sig")       # also handles Excel's invisible BOM
    except UnicodeDecodeError:
        raise ServiceError("The file must be a UTF-8 CSV.")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ServiceError("The file is empty.")
    headers = {h.strip().lower(): h for h in reader.fieldnames if h}
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        raise ServiceError(f"Missing column(s): {', '.join(missing)}. "
                           "The header row must be: title,category,code")

    rows = list(reader)
    if len(rows) > MAX_ROWS:
        raise ServiceError(f"Too many rows (limit {MAX_ROWS}).")

    codes_in_db = {code for (code,) in db.query(Item.code).all()}
    seen_in_file = set()
    imported = 0
    failed = []

    for index, row in enumerate(rows):
        row_number = index + 2               # header is row 1, like a spreadsheet
        title = (row.get(headers["title"]) or "").strip()
        category = (row.get(headers["category"]) or "").strip()
        code = (row.get(headers["code"]) or "").strip().upper()
        if not (title or category or code):
            continue                         # skip completely blank lines

        def fail(reason):
            failed.append({"row": row_number, "title": title, "code": code, "reason": reason})

        problems = [name for name, value in
                    (("title", title), ("category", category), ("code", code)) if not value]
        if problems:
            fail("Missing " + ", ".join(problems))
        elif code in seen_in_file:
            fail(f"Code '{code}' appears earlier in this file")
        elif code in codes_in_db:
            fail(f"Code '{code}' already exists in the catalogue")
        else:
            try:
                with db.begin_nested():      # a savepoint: only this row is undone on error
                    db.add(Item(title=title, category=category, code=code))
                seen_in_file.add(code)
                imported += 1
            except IntegrityError:           # someone else added the same code meanwhile
                fail(f"Code '{code}' already exists in the catalogue")

    db.commit()
    return {"imported": imported, "failed": failed, "total": len(rows)}


# ---------- CSV export of items currently out ----------

def _safe(value) -> str:
    """Stops spreadsheet programs from running text like '=SUM(...)' as a formula."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def items_out_csv(db: Session) -> str:
    loans = (db.query(Loan)
             .join(Item, Loan.item_id == Item.id)
             .join(User, Loan.borrower_id == User.id)
             .filter(Loan.status == "issued")
             .options(contains_eager(Loan.item), contains_eager(Loan.borrower))
             .order_by(Loan.due_at.asc(), Loan.id.asc())
             .all())
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["item_code", "item_title", "category", "borrower_name",
                     "borrower_email", "issued_at", "due_at", "overdue"])
    for loan in loans:
        writer.writerow([
            _safe(loan.item.code), _safe(loan.item.title), _safe(loan.item.category),
            _safe(loan.borrower.name), _safe(loan.borrower.email),
            loan.issued_at.isoformat() if loan.issued_at else "",
            loan.due_at.isoformat() if loan.due_at else "",
            "yes" if loan.is_overdue else "no",
        ])
    return buffer.getvalue()