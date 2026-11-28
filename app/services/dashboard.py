from datetime import datetime, time, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Item, Loan, User, item_custodians, utc_now

OPEN_STATUSES = ("requested", "issued")


def get_dashboard(db: Session) -> dict:
    now = utc_now()

    # --- Week boundaries: weeks start on Monday (UTC). Last 8 weeks, oldest first. ---
    today = now.date()
    this_monday = today - timedelta(days=today.weekday())      # Monday = 0
    week_starts = [this_monday - timedelta(weeks=i) for i in range(7, -1, -1)]
    window_start = datetime.combine(week_starts[0], time.min, tzinfo=timezone.utc)

    # --- Headline numbers ---
    total_items = (db.query(func.count(Item.id))
                   .filter(Item.is_archived.is_(False)).scalar())
    # One open loan per item is guaranteed, so issued loans = items currently out.
    items_out = db.query(func.count(Loan.id)).filter(Loan.status == "issued").scalar()
    items_overdue = (db.query(func.count(Loan.id))
                     .filter(Loan.status == "issued", Loan.due_at < now).scalar())

    # --- Returned per week: the database groups by week, we fill the empty weeks ---
    week_bucket = func.date_trunc("week", func.timezone("UTC", Loan.returned_at))
    rows = (db.query(week_bucket, func.count(Loan.id))
            .filter(Loan.returned_at >= window_start)
            .group_by(week_bucket).all())
    counts_by_week = {bucket.date(): n for bucket, n in rows}
    weekly_values = [counts_by_week.get(week, 0) for week in week_starts]
    weekly_labels = [week.isoformat() for week in week_starts]

    # --- Loans by status (all four always shown, even if zero) ---
    status_counts = {s: 0 for s in ("requested", "issued", "returned", "lost")}
    for status, n in db.query(Loan.status, func.count(Loan.id)).group_by(Loan.status).all():
        status_counts[status] = n

    # --- Loans by custodian ---
    # A loan counts for every custodian of its item. Librarians with no items show 0.
    custodian_rows = (
        db.query(
            User.name,
            func.count(func.distinct(item_custodians.c.item_id)),
            func.count(Loan.id),
            func.count(Loan.id).filter(Loan.status.in_(OPEN_STATUSES)),
        )
        .select_from(User)
        .outerjoin(item_custodians, item_custodians.c.user_id == User.id)
        .outerjoin(Loan, Loan.item_id == item_custodians.c.item_id)
        .filter(User.role == "librarian")
        .group_by(User.id, User.name)
        .order_by(User.name)
        .all()
    )
    by_custodian = [{"name": name, "item_count": items, "loans": loans, "open": open_}
                    for name, items, loans, open_ in custodian_rows]

    return {
        "total_items": total_items,
        "items_out": items_out,
        "items_overdue": items_overdue,
        "returned_this_week": weekly_values[-1],   # last bucket = the current week
        "status_counts": status_counts,
        "by_custodian": by_custodian,
        "weekly_labels": weekly_labels,
        "weekly_values": weekly_values,
    }