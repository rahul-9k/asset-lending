from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import librarian_required
from app.models import utc_now
from app.services import alerts as alerts_service
from app.templating import templates

router = APIRouter()


@router.get("/alerts")
def alerts_page(request: Request, user=Depends(librarian_required), db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request, "alerts.html",
        {"user": user, "alerts": alerts_service.list_active_alerts(db), "now": utc_now()})


@router.post("/alerts/{loan_id}/dismiss")
def dismiss(loan_id: int, user=Depends(librarian_required), db: Session = Depends(get_db)):
    alerts_service.dismiss_alert(db, loan_id, user)
    return RedirectResponse("/alerts", status_code=303)