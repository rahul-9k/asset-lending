from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import librarian_required
from app.models import utc_now
from app.services import bulk as bulk_service
from app.templating import templates

router = APIRouter()


@router.post("/loans/bulk-return")
def bulk_return(request: Request, loan_ids: list[int] = Form(default=[]),
                note: str = Form(""), user=Depends(librarian_required),
                db: Session = Depends(get_db)):
    report = bulk_service.bulk_return(db, loan_ids, user, note)
    ok = sum(1 for r in report if r["ok"])
    return templates.TemplateResponse(
        request, "bulk_return_result.html",
        {"user": user, "report": report, "ok": ok, "failed": len(report) - ok})


@router.get("/import/items")
def import_page(request: Request, user=Depends(librarian_required)):
    return templates.TemplateResponse(request, "import_items.html", {"user": user, "result": None})


@router.post("/import/items")
def import_items(request: Request, file: UploadFile = File(...),
                 user=Depends(librarian_required), db: Session = Depends(get_db)):
    raw = file.file.read(bulk_service.MAX_BYTES + 1)   # read one byte past the limit to detect too-large
    result = bulk_service.import_items(db, raw)
    return templates.TemplateResponse(request, "import_items.html", {"user": user, "result": result})


@router.get("/export/items-out.csv")
def export_items_out(user=Depends(librarian_required), db: Session = Depends(get_db)):
    content = bulk_service.items_out_csv(db)
    filename = f"items-out-{utc_now().strftime('%Y%m%d')}.csv"
    return Response(content, media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})