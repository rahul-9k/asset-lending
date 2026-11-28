from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import librarian_required, login_required
from app.services import items as items_service
from app.services import loans as loans_service
from app.templating import templates
from urllib.parse import urlencode

router = APIRouter()


@router.post("/items/{item_id}/request")
def request_item(item_id: int, user=Depends(login_required), db: Session = Depends(get_db)):
    loan = loans_service.request_item(db, item_id, user)
    return RedirectResponse(f"/loans/{loan.id}", status_code=303)


@router.get("/items/{item_id}/lend")
def lend_page(request: Request, item_id: int,
              user=Depends(librarian_required), db: Session = Depends(get_db)):
    item = items_service.get_item_or_404(db, item_id)
    return templates.TemplateResponse(
        request, "loan_new.html",
        {"user": user, "item": item, "members": loans_service.list_members(db),
         "default_days": loans_service.DEFAULT_LOAN_DAYS})


@router.post("/items/{item_id}/lend")
def lend(item_id: int, borrower_id: int = Form(...), days: int = Form(7),
         note: str = Form(""), user=Depends(librarian_required), db: Session = Depends(get_db)):
    loan = loans_service.lend_directly(db, item_id, borrower_id, user, days, note)
    return RedirectResponse(f"/loans/{loan.id}", status_code=303)


@router.get("/my-loans")
def my_loans(request: Request, user=Depends(login_required), db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request, "my_loans.html", {"user": user, "loans": loans_service.loans_for_user(db, user)})


@router.get("/loans/{loan_id}")
def loan_detail(request: Request, loan_id: int,
                user=Depends(login_required), db: Session = Depends(get_db)):
    loan = loans_service.get_loan_or_404(db, loan_id)
    if user.role != "librarian" and loan.borrower_id != user.id:
        raise HTTPException(status_code=403, detail="You can only view your own loans.")
    return templates.TemplateResponse(
        request, "loan_detail.html",
        {"user": user, "loan": loan, "default_days": loans_service.DEFAULT_LOAN_DAYS})


@router.post("/loans/{loan_id}/issue")
def issue(loan_id: int, days: int = Form(7), note: str = Form(""),
          user=Depends(librarian_required), db: Session = Depends(get_db)):
    loans_service.issue_loan(db, loan_id, user, days, note)
    return RedirectResponse(f"/loans/{loan_id}", status_code=303)


@router.post("/loans/{loan_id}/return")
def return_(loan_id: int, note: str = Form(""),
            user=Depends(librarian_required), db: Session = Depends(get_db)):
    loans_service.return_loan(db, loan_id, user, note)
    return RedirectResponse(f"/loans/{loan_id}", status_code=303)


@router.post("/loans/{loan_id}/lost")
def lost(loan_id: int, note: str = Form(""),
         user=Depends(librarian_required), db: Session = Depends(get_db)):
    loans_service.mark_lost(db, loan_id, user, note)
    return RedirectResponse(f"/loans/{loan_id}", status_code=303)

def _to_int(value: str):
    """Empty form fields arrive as '', so convert only real numbers."""
    return int(value) if value.isdigit() else None


@router.get("/loans")
def loans_list(request: Request, q: str = "", status: str = "", item_id: str = "",
               borrower_id: str = "", sort: str = "requested_at", direction: str = "desc",
               page: int = 1, user=Depends(login_required), db: Session = Depends(get_db)):
    result = loans_service.search_loans(
        db, user, q=q, status=status, item_id=_to_int(item_id),
        borrower_id=_to_int(borrower_id), sort=sort, direction=direction, page=page)
    filters = {k: v for k, v in {"q": q, "status": status,
                                 "item_id": item_id, "borrower_id": borrower_id}.items() if v}
    items, members = loans_service.filter_choices(db)
    return templates.TemplateResponse(request, "loans_list.html", {
        "user": user, **result, "items": items, "members": members,
        "q": q, "status": status, "item_id": item_id, "borrower_id": borrower_id,
        "filter_qs": urlencode(filters),
        "sort_qs": urlencode({**filters, "sort": result["sort"], "direction": result["direction"]}),
    })