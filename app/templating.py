from pathlib import Path
from fastapi.templating import Jinja2Templates

from app.database import SessionLocal
from app.services import alerts as alerts_service


def alert_count() -> int:
    """Count active overdue alerts so base.html can show the badge for librarians."""
    db = SessionLocal()
    try:
        return alerts_service.count_active_alerts(db)
    finally:
        db.close()


# One shared template loader, so every route finds the same templates folder.
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
templates.env.globals["alert_count"] = alert_count