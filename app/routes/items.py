from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import librarian_required, login_required
from app.services import items as items_service
from app.services.errors import ServiceError
from app.templating import templates

router = APIRouter(prefix="/items")


@router.get("")
def list_page(request: Request, view: str = "all",
              user=Depends(login_required), db: Session = Depends(get_db)):
    if view not in ("all", "mine", "archived"):
        view = "all"
    if view != "all" and user.role != "librarian":
        raise HTTPException(status_code=403, detail="Only librarians can use this view.")
    items = items_service.list_items(db, view, user)
    open_loans = items_service.open_loans_by_item(db, items)
    lost_ids = items_service.lost_item_ids(db, items)
    return templates.TemplateResponse(
        request, "item_list.html",
        {"user": user, "items": items, "open_loans": open_loans, "view": view, "lost_ids": lost_ids})


@router.get("/new")
def new_page(request: Request, user=Depends(librarian_required)):
    return templates.TemplateResponse(
        request, "item_form.html",
        {"user": user, "item": None, "form": {}, "error": None})


@router.post("/new")
def create(request: Request, title: str = Form(...), category: str = Form(...),
           code: str = Form(...), user=Depends(librarian_required),
           db: Session = Depends(get_db)):
    try:
        item = items_service.create_item(db, title, category, code)
    except ServiceError as e:
        return templates.TemplateResponse(
            request, "item_form.html",
            {"user": user, "item": None, "error": e.message,
             "form": {"title": title, "category": category, "code": code}},
            status_code=e.status_code)
    return RedirectResponse(f"/items/{item.id}", status_code=303)


@router.get("/{item_id}")
def detail(request: Request, item_id: int,
           user=Depends(login_required), db: Session = Depends(get_db)):
    item = items_service.get_item_or_404(db, item_id)
    loans = item.loans  # newest first (set in models.py)
    if user.role != "librarian":  # members only see their own loans
        loans = [loan for loan in loans if loan.borrower_id == user.id]
    open_loan = items_service.open_loans_by_item(db, [item]).get(item.id)
    lost = item.id in items_service.lost_item_ids(db, [item])
    return templates.TemplateResponse(
        request, "item_detail.html",
        {"user": user, "item": item, "loans": loans,
         "open_loan": open_loan, "lost": lost,
         "librarians": items_service.list_librarians(db)})

@router.get("/{item_id}/edit")
def edit_page(request: Request, item_id: int,
              user=Depends(librarian_required), db: Session = Depends(get_db)):
    item = items_service.get_item_or_404(db, item_id)
    form = {"title": item.title, "category": item.category, "code": item.code}
    return templates.TemplateResponse(
        request, "item_form.html", {"user": user, "item": item, "form": form, "error": None})


@router.post("/{item_id}/edit")
def edit(request: Request, item_id: int, title: str = Form(...), category: str = Form(...),
         code: str = Form(...), user=Depends(librarian_required),
         db: Session = Depends(get_db)):
    item = items_service.get_item_or_404(db, item_id)
    try:
        items_service.update_item(db, item, title, category, code)
    except ServiceError as e:
        return templates.TemplateResponse(
            request, "item_form.html",
            {"user": user, "item": item, "error": e.message,
             "form": {"title": title, "category": category, "code": code}},
            status_code=e.status_code)
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/{item_id}/archive")
def archive(item_id: int, user=Depends(librarian_required), db: Session = Depends(get_db)):
    item = items_service.get_item_or_404(db, item_id)
    items_service.archive_item(db, item)  # a ServiceError becomes an error page
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/{item_id}/restore")
def restore(item_id: int, user=Depends(librarian_required), db: Session = Depends(get_db)):
    item = items_service.get_item_or_404(db, item_id)
    items_service.restore_item(db, item)
    return RedirectResponse(f"/items/{item_id}", status_code=303)

@router.post("/{item_id}/custodians")
def add_custodian(item_id: int, librarian_id: int = Form(...),
                  user=Depends(librarian_required), db: Session = Depends(get_db)):
    item = items_service.get_item_or_404(db, item_id)
    items_service.add_custodian(db, item, librarian_id)
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/{item_id}/custodians/{user_id}/remove")
def remove_custodian(item_id: int, user_id: int,
                     user=Depends(librarian_required), db: Session = Depends(get_db)):
    item = items_service.get_item_or_404(db, item_id)
    items_service.remove_custodian(db, item, user_id)
    return RedirectResponse(f"/items/{item_id}", status_code=303)