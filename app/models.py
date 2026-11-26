from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    """Return the current time in UTC (timezone-aware)."""
    return datetime.now(timezone.utc)


# Many-to-many link table between items and librarians (custodians).
# Using a plain Table because there are no extra columns on the link itself.
# Composite primary key prevents assigning the same librarian twice to one item.
item_custodians = Table(
    "item_custodians",
    Base.metadata,
    Column("item_id", Integer, ForeignKey("items.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    # Role is either "librarian" or "member" (enforced on the server).
    role = Column(String, nullable=False, default="member")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    # Loans where this user is the borrower.
    loans = relationship("Loan", back_populates="borrower")

    # Items this user is assigned to look after as a custodian.
    custodian_items = relationship(
        "Item",
        secondary=item_custodians,
        back_populates="custodians",
    )


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    category = Column(String, nullable=False)
    # Identifying code (e.g. "CAM-001"), unique across the catalogue.
    code = Column(String, unique=True, nullable=False, index=True)
    # Soft-archive flag so archiving hides the item without deleting loan history.
    is_archived = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    # Every loan ever made for this item, newest request first.
    loans = relationship(
        "Loan",
        back_populates="item",
        order_by="Loan.requested_at.desc()",
    )

    # Librarians assigned as custodians for this item.
    custodians = relationship(
        "User",
        secondary=item_custodians,
        back_populates="custodian_items",
    )


class Loan(Base):
    __tablename__ = "loans"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False, index=True)
    borrower_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Stored states: "requested", "issued", "returned", "lost".
    # "overdue" is NEVER stored here; it is computed from status and due_at.
    status = Column(String, nullable=False, default="requested", index=True)

    requested_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    issued_at = Column(DateTime(timezone=True), nullable=True)
    due_at = Column(DateTime(timezone=True), nullable=True)
    returned_at = Column(DateTime(timezone=True), nullable=True)
    lost_at = Column(DateTime(timezone=True), nullable=True)

    item = relationship("Item", back_populates="loans")
    borrower = relationship("User", back_populates="loans")

    # Append-only timeline of everything that happened on this loan.
    events = relationship(
        "LoanEvent",
        back_populates="loan",
        order_by="LoanEvent.created_at.asc()",
    )

    # Optional dismissal record if this loan became overdue and a librarian dismissed the alert.
    alert_dismissal = relationship(
        "AlertDismissal",
        back_populates="loan",
        uselist=False,
    )

    __table_args__ = (
        # Safety net in the database: only ONE loan per item may be "requested"
        # or "issued" at a time. Even if two requests arrive at the same moment,
        # Postgres rejects the second one.
        Index(
            "one_open_loan_per_item",
            "item_id",
            unique=True,
            postgresql_where=text("status IN ('requested', 'issued')"),
        ),
    )

    @property
    def is_overdue(self) -> bool:
        """Compute overdue status dynamically instead of storing it in the DB."""
        if self.status != "issued" or self.due_at is None:
            return False
        return self.due_at < utc_now()


class LoanEvent(Base):
    """Append-only history log for a loan. Never update or delete rows here."""

    __tablename__ = "loan_events"

    id = Column(Integer, primary_key=True, index=True)
    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=False, index=True)
    # The user who performed this action (member requesting, or librarian issuing/returning/etc.).
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    # Examples: "requested", "issued", "returned", "lost".
    event_type = Column(String, nullable=False)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    loan = relationship("Loan", back_populates="events")
    actor = relationship("User")


class AlertDismissal(Base):
    """Tracks dismissed overdue alerts per loan (not per item)."""

    __tablename__ = "alert_dismissals"

    id = Column(Integer, primary_key=True, index=True)
    # Unique per loan so dismissing an alert hides it only for this specific loan.
    # If the item is borrowed again later and goes overdue, the new loan has a new alert.
    loan_id = Column(Integer, ForeignKey("loans.id"), unique=True, nullable=False)
    dismissed_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    dismissed_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    loan = relationship("Loan", back_populates="alert_dismissal")
    dismissed_by = relationship("User")
