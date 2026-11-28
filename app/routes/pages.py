from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import login_required
from app.services import dashboard as dashboard_service
from app.templating import templates

router = APIRouter()


@router.get("/")
def home(request: Request, user=Depends(login_required), db: Session = Depends(get_db)):
    data = dashboard_service.get_dashboard(db)
    return templates.TemplateResponse(request, "dashboard.html", {"user": user, **data})