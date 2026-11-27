from fastapi import APIRouter, Depends, Request

from app.dependencies import login_required
from app.templating import templates

router = APIRouter()


@router.get("/")
def home(request: Request, user=Depends(login_required)):
    return templates.TemplateResponse(request, "home.html", {"user": user})