import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.services import loans

PASSWORD = "pw12345"


@pytest.fixture()
def client(db):
    """A fake browser that talks to the app but uses our rolled-back test session."""
    def _use_test_session():
        yield db
    app.dependency_overrides[get_db] = _use_test_session
    with TestClient(app, follow_redirects=False) as c:
        yield c
    app.dependency_overrides.clear()


def _login(client, user):
    response = client.post("/login", data={"email": user.email, "password": PASSWORD})
    assert response.status_code == 303


def test_logged_out_user_is_sent_to_login(client):
    response = client.get("/")
    assert response.status_code == 303 and response.headers["location"] == "/login"


def test_member_cannot_return_but_librarian_can(client, db, make_user, make_item):
    member = make_user("member", PASSWORD)
    lib = make_user("librarian", PASSWORD)
    loan = loans.lend_directly(db, make_item().id, member.id, lib, 7, None)

    _login(client, member)
    assert client.post(f"/loans/{loan.id}/return", data={"note": ""}).status_code == 403
    db.refresh(loan)
    assert loan.status == "issued"                   # nothing changed

    client.post("/logout")
    _login(client, lib)
    assert client.post(f"/loans/{loan.id}/return", data={"note": ""}).status_code == 303
    db.refresh(loan)
    assert loan.status == "returned"


def test_member_is_blocked_from_librarian_pages(client, make_user):
    _login(client, make_user("member", PASSWORD))
    for path in ("/alerts", "/import/items", "/items/new", "/export/items-out.csv"):
        assert client.get(path).status_code == 403