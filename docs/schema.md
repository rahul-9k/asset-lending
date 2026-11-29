# Schema

## Tables and columns
- **users:** id (int, PK), email (string, unique), name, password_hash, role ("librarian" or
  "member"), created_at (timestamptz).
- **items:** id, title, category, code (string, unique), is_archived (bool), created_at.
- **loans:** id, item_id (FK to items), borrower_id (FK to users), status (requested / issued /
  returned / lost), requested_at, issued_at, due_at, returned_at, lost_at (all timestamptz;
  the last four can be empty).
- **loan_events:** id, loan_id (FK), actor_id (FK to users), event_type, note (text), created_at.
- **item_custodians:** item_id (FK), user_id (FK), together the primary key.
- **alert_dismissals:** id, loan_id (FK, unique), dismissed_by_id (FK to users), dismissed_at.

## Relationships
- One-to-many: user to loans, item to loans, loan to loan_events, user to loan_events (as actor).
- Many-to-many: items and custodian librarians, through item_custodians.
- One-to-one: a loan has at most one alert dismissal.

## Database vs application constraints
- **Database:** unique email, unique item code, foreign keys, composite key on item_custodians,
  one dismissal per loan, and a partial unique index allowing only one requested/issued loan per
  item. These are rules that must hold even if two requests collide.
- **Application:** allowed status changes, who may do what (roles), and that loan_events is never
  edited or deleted. These depend on who is acting or on business logic, so they live in the services.
  The history table is protected only by the application: there is no edit or delete code for it. The database itself would still accept a direct edit, and a trigger would be the next step.

## Deliberate denormalisation
issued_at, returned_at and lost_at on loans duplicate information in loan_events. I kept them
so queries like "returned this week" and "overdue" are simple. loan_events stays the full history.

## What would break first at 100x the data
- The loans search uses ILIKE with a leading wildcard on item titles and borrower names, which cannot use a normal index. It would become a full scan; a trigram index or full-text search would fix it.
- Offset paging gets slower on deep pages; cursor paging would fix that.
- The dashboard runs several count queries on every page load, and the alert badge adds one on every librarian page. At scale these would be cached or kept as running totals.
- The filter dropdowns list every item and member, which would need to become search-as-you-type.
- loan_events grows fastest of all the tables (several rows per loan); it is indexed by loan, but old rows could be archived.