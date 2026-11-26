"""Fills the database with demo data. WARNING: wipes all tables first.
Run with:  python seed.py
"""
from datetime import timedelta

from app.database import engine, Base, SessionLocal
from app.models import User, Item, Loan, LoanEvent, utc_now
from app.security import hash_password

DEMO_PASSWORD = "password123"


def add_event(db, loan, actor, event_type, when, note=None):
    db.add(LoanEvent(loan_id=loan.id, actor_id=actor.id,
                     event_type=event_type, created_at=when, note=note))


def make_loan(db, item, borrower, librarian, status,
              requested_days_ago, returned_days_ago=None):
    """Creates a loan in the given state plus its history events."""
    now = utc_now()
    requested_at = now - timedelta(days=requested_days_ago)
    loan = Loan(item_id=item.id, borrower_id=borrower.id,
                status=status, requested_at=requested_at)

    if status in ("issued", "returned", "lost"):
        loan.issued_at = requested_at + timedelta(days=1)
        loan.due_at = loan.issued_at + timedelta(days=7)   # 7-day loans
    if status == "returned":
        loan.returned_at = now - timedelta(days=returned_days_ago)
    if status == "lost":
        loan.lost_at = now - timedelta(days=2)

    db.add(loan)
    db.flush()  # gives the loan an id so events can point to it

    add_event(db, loan, borrower, "requested", requested_at)
    if loan.issued_at:
        add_event(db, loan, librarian, "issued", loan.issued_at)
    if loan.returned_at:
        add_event(db, loan, librarian, "returned", loan.returned_at)
    if loan.lost_at:
        add_event(db, loan, librarian, "lost", loan.lost_at, note="Not found after search")
    return loan


def main():
    # Start from a clean slate (demo data only!).
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()

    # --- Users: 2 librarians, 3 members (same demo password) ---
    pw = hash_password(DEMO_PASSWORD)
    lib1 = User(name="Alice Librarian", email="librarian@example.com", password_hash=pw, role="librarian")
    lib2 = User(name="Bob Librarian", email="librarian2@example.com", password_hash=pw, role="librarian")
    m1 = User(name="Maya Member", email="member@example.com", password_hash=pw, role="member")
    m2 = User(name="Dev Member", email="member2@example.com", password_hash=pw, role="member")
    m3 = User(name="Sara Member", email="member3@example.com", password_hash=pw, role="member")
    db.add_all([lib1, lib2, m1, m2, m3])
    db.flush()

    # --- Items: 15 ---
    rows = [
        ("Canon DSLR Camera", "Camera", "CAM-001"),
        ("Sony Mirrorless Camera", "Camera", "CAM-002"),
        ("GoPro Action Camera", "Camera", "CAM-003"),
        ("Epson Projector", "Projector", "PRJ-001"),
        ("BenQ Projector", "Projector", "PRJ-002"),
        ("Cordless Drill", "Tools", "TLS-001"),
        ("Circular Saw", "Tools", "TLS-002"),
        ("Socket Wrench Set", "Tools", "TLS-003"),
        ("Tripod", "Accessories", "ACC-001"),
        ("Portable PA Speaker", "Audio", "AUD-001"),
        ("Wireless Microphone Kit", "Audio", "AUD-002"),
        ("Folding Table", "Furniture", "FUR-001"),
        ("Extension Cord 20m", "Accessories", "ACC-002"),
        ("Laptop Stand", "Accessories", "ACC-003"),
        ("Soldering Station", "Tools", "TLS-004"),
    ]
    items = [Item(title=t, category=c, code=code) for t, c, code in rows]
    db.add_all(items)
    db.flush()

    # --- Custodians: Alice looks after even-numbered items, Bob odd-numbered ---
    for i, item in enumerate(items):
        item.custodians.append(lib1 if i % 2 == 0 else lib2)
    items[0].custodians.append(lib2)   # camera has two custodians

    # --- Closed (returned) loans spread over ~8 weeks, for the dashboard chart ---
    members = [m1, m2, m3]
    returned_days_ago = [2, 4, 9, 12, 16, 20, 27, 34, 41, 48]
    for n, days in enumerate(returned_days_ago):
        item = items[5 + n % 10]          # items 5..14
        make_loan(db, item, members[n % 3], lib1, "returned",
                  requested_days_ago=days + 6, returned_days_ago=days)

    # --- Open loans: at most ONE per item (the database enforces this) ---
    make_loan(db, items[0], m1, lib1, "requested", requested_days_ago=1)   # waiting
    make_loan(db, items[1], m2, lib1, "issued", requested_days_ago=3)      # on time
    make_loan(db, items[2], m3, lib2, "issued", requested_days_ago=20)     # OVERDUE
    make_loan(db, items[3], m1, lib2, "issued", requested_days_ago=12)     # OVERDUE
    make_loan(db, items[4], m2, lib1, "lost", requested_days_ago=30)       # lost

    # Archive one item that still has loan history, to show archiving keeps history.
    items[14].is_archived = True

    db.commit()
    db.close()
    print("Seeded: 5 users, 15 items, loans + history added.")
    print(f"Demo password for everyone: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()