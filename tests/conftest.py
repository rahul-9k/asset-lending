import uuid

import pytest
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Item, User
from app.security import hash_password


def _uid() -> str:
    return uuid.uuid4().hex[:8]


@pytest.fixture()
def db():
    """A database session whose changes are all undone when the test ends."""
    connection = engine.connect()
    outer = connection.begin()                       # the big transaction we will undo
    session = Session(bind=connection, join_transaction_mode="create_savepoint",
                      autoflush=False)               # commits inside tests become savepoints
    yield session
    session.close()
    outer.rollback()                                 # throw everything away
    connection.close()


@pytest.fixture()
def make_user(db):
    """Creates a throwaway user. Only hashes a real password if one is given (hashing is slow)."""
    def _make(role="member", password=None):
        user = User(name=f"Test {role}", email=f"{_uid()}@test.local", role=role,
                    password_hash=hash_password(password) if password else "not-a-real-hash")
        db.add(user)
        db.commit()
        return user
    return _make


@pytest.fixture()
def make_item(db):
    """Creates a throwaway catalogue item with a unique code."""
    def _make():
        item = Item(title="Test item", category="Test", code=f"TEST-{_uid()}".upper())
        db.add(item)
        db.commit()
        return item
    return _make