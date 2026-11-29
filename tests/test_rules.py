import uuid
from datetime import timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Loan, utc_now
from app.services import alerts, bulk, loans
from app.services.errors import ServiceError


def test_second_request_on_same_item_is_refused(db, make_user, make_item):
    item, a, b = make_item(), make_user(), make_user()
    loans.request_item(db, item.id, a)
    with pytest.raises(ServiceError) as err:
        loans.request_item(db, item.id, b)
    assert "open loan" in err.value.message


def test_database_itself_blocks_two_open_loans(db, make_user, make_item):
    # Skips the service on purpose: the database index must refuse on its own.
    item, a, b = make_item(), make_user(), make_user()
    db.add(Loan(item_id=item.id, borrower_id=a.id, status="requested"))
    db.commit()
    db.add(Loan(item_id=item.id, borrower_id=b.id, status="issued"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_lifecycle_records_history_in_order(db, make_user, make_item):
    item, member, lib = make_item(), make_user(), make_user("librarian")
    loan = loans.request_item(db, item.id, member)
    loans.issue_loan(db, loan.id, lib, 7, "checked")
    loans.return_loan(db, loan.id, lib, None)
    db.refresh(loan)
    assert loan.status == "returned"
    assert [e.event_type for e in loan.events] == ["requested", "issued", "returned"]
    assert [e.actor_id for e in loan.events] == [member.id, lib.id, lib.id]


def test_illegal_moves_are_rejected_with_a_reason(db, make_user, make_item):
    item, member, lib = make_item(), make_user(), make_user("librarian")
    loan = loans.request_item(db, item.id, member)
    with pytest.raises(ServiceError) as err:         # requested -> returned is not allowed
        loans.return_loan(db, loan.id, lib, None)
    assert "cannot be changed" in err.value.message
    loans.issue_loan(db, loan.id, lib, 7, None)
    loans.return_loan(db, loan.id, lib, None)
    with pytest.raises(ServiceError):                # a finished loan can't be issued again
        loans.issue_loan(db, loan.id, lib, 7, None)
    with pytest.raises(ServiceError):                # ...or marked lost
        loans.mark_lost(db, loan.id, lib, None)


def test_overdue_is_computed_not_stored():
    assert Loan(status="issued", due_at=utc_now() - timedelta(days=1)).is_overdue
    assert not Loan(status="issued", due_at=utc_now() + timedelta(days=1)).is_overdue
    assert not Loan(status="returned", due_at=utc_now() - timedelta(days=1)).is_overdue


def _make_overdue_loan(db, item, member, lib):
    loan = loans.lend_directly(db, item.id, member.id, lib, 7, None)
    loan.due_at = utc_now() - timedelta(days=2)      # pretend it was due two days ago
    db.commit()
    return loan


def test_dismissed_alert_comes_back_on_a_new_loan(db, make_user, make_item):
    item, member, lib = make_item(), make_user(), make_user("librarian")
    active = lambda: {loan.id for loan in alerts.list_active_alerts(db)}

    loan_a = _make_overdue_loan(db, item, member, lib)
    assert loan_a.id in active()
    alerts.dismiss_alert(db, loan_a.id, lib)
    assert loan_a.id not in active()

    loans.return_loan(db, loan_a.id, lib, None)
    loan_b = _make_overdue_loan(db, item, member, lib)   # same item, NEW loan
    assert loan_b.id in active()                         # the alert is back
    assert loan_a.id not in active()                     # the old one stays dismissed


def test_cannot_dismiss_alert_for_loan_that_is_not_overdue(db, make_user, make_item):
    lib, member = make_user("librarian"), make_user()
    loan = loans.lend_directly(db, make_item().id, member.id, lib, 7, None)
    with pytest.raises(ServiceError):
        alerts.dismiss_alert(db, loan.id, lib)


def test_member_only_sees_own_loans(db, make_user, make_item):
    a, b = make_user(), make_user()
    loan_a = loans.request_item(db, make_item().id, a)
    loan_b = loans.request_item(db, make_item().id, b)
    ids = {loan.id for loan in loans.search_loans(db, a)["loans"]}
    assert loan_a.id in ids and loan_b.id not in ids


def test_bulk_return_reports_each_loan(db, make_user, make_item):
    lib, member = make_user("librarian"), make_user()
    issued1 = loans.lend_directly(db, make_item().id, member.id, lib, 7, None)
    issued2 = loans.lend_directly(db, make_item().id, member.id, lib, 7, None)
    requested = loans.request_item(db, make_item().id, member)

    report = bulk.bulk_return(db, [issued1.id, issued2.id, requested.id, 999999999], lib, None)
    assert [r["ok"] for r in report] == [True, True, False, False]

    again = bulk.bulk_return(db, [issued1.id], lib, None)     # already returned
    assert again[0]["ok"] is False and "returned" in again[0]["message"]


def test_csv_import_reports_bad_rows_and_keeps_good_ones(db, make_item):
    existing = make_item()
    s = uuid.uuid4().hex[:6]
    csv_text = (
        "title,category,code\n"
        f"Good One,Tools,T1-{s}\n"          # row 2: fine
        f"Dup of DB,Tools,{existing.code}\n"  # row 3: code already in the catalogue
        f",Tools,T2-{s}\n"                  # row 4: missing title
        f"Dup in file,Tools,t1-{s}\n"       # row 5: same code as row 2 (case ignored)
        f"Good Two,Tools,T3-{s}\n"          # row 6: fine
    )
    result = bulk.import_items(db, csv_text.encode())
    assert result["imported"] == 2
    assert [f["row"] for f in result["failed"]] == [3, 4, 5]