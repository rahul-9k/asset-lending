from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User


def get_current_user(request: Request, db: Session = Depends(get_db)):
    """Returns the logged-in User, or None if nobody is logged in."""
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    return db.get(User, user_id)


def login_required(user=Depends(get_current_user)):
    """Use on any route that needs a logged-in user."""
    if user is None:
        raise HTTPException(status_code=401, detail="Please log in.")
    return user


def librarian_required(user=Depends(login_required)):
    """Use on any route that only librarians may use. Checked on the SERVER."""
    if user.role != "librarian":
        raise HTTPException(status_code=403, detail="Only librarians can do this.")
    return user