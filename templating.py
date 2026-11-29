from app.database import SessionLocal
from app.services import alerts as alerts_service


def alert_count() -> int:
    """Called from base.html on every page a librarian opens, to fill the badge."""
    db = SessionLocal()
    try:
        return alerts_service.count_active_alerts(db)
    finally:
        db.close()


# Makes alert_count() usable inside any template.
templates.env.globals["alert_count"] = alert_count