# AI prompts

I used AI throughout: Claude (chat) for planning and guidance, and the Google Antigravity agent for code drafts. This log covers prompts that shaped the design or produced code. Environment/setup troubleshooting is left out. I review every change before committing.

## Planning and scoping

### Prompt
Pasted the assignment brief and asked about preferring Python (FastAPI or Flask), and how to approach the architecture.

### What you got
A suggested stack (FastAPI, SQLAlchemy, Postgres, Jinja + HTMX, Alembic), a schema sketch, a rule list (including a database index and a trigger for history), and a build order.

### What you corrected
It was heavier than I could comfortably explain. I used a simpler version and dropped HTMX, Alembic and the database trigger, keeping plain Jinja forms and create_all.

### Prompt
Asked if I should write the architecture doc first.

### What you got
Advice to draft architecture.md in short form now and expand it once something runs.

### What you corrected
Nothing. I followed it, and kept architecture.md short until login and loans exist.

## Database models

### Prompt
Gave Antigravity the project context and asked for app/models.py with six tables: users, items, loans, loan_events, item_custodians, alert_dismissals.

### What you got
models.py with the right tables, relationships and an is_overdue property. It also added issued_at / returned_at / lost_at columns I had not asked for.

### What you corrected
It left out the partial unique index that stops two open loans on one item. I noticed it while reviewing and added it by hand. I kept the extra timestamp columns and recorded them as deliberate denormalisation in schema.md.

## Seed data

### Prompt
Used Claude to draft a seed script that creates demo users, items and loans in different states (requested, issued, overduereturned, lost), with matching history events and a password helper.

### What you got
seed.py and app/security.py (bcrypt hashing).

### What you corrected
Asked Antigravity to review seed.py. It flagged two inaccurate comments: one claimed the database enforced one open loan per item before the index was in my models, and one said an archived item had no loans when it had a returned loan. I fixed the missing index and the comment, then re-ran the seed and confirmed the index in Postgres.

## Login and role guards

### Prompt
Used Claude to draft session-cookie login and logout, with login_required and librarian_required dependencies, and a simple error page.

### What you got
Login routes, a signed session cookie, and 401 (redirect to login) / 403 (error page) guards.

### What you corrected
Nothing needed after testing: correct login, wrong password, logout, and a member being blocked from a librarian-only page (403).

## Catalogue

### Prompt
Used Claude to draft the catalogue (list with all / mine / archived views, create, edit, archive, restore, item page with loan history), keeping the rules in a service file.

### What you got
items service and routes, and four templates. Rules included: required fields, unique uppercase codes, archive refused while an item has an open loan, members see only their own loans.

### What you corrected
Nothing needed after testing: duplicate code error, archive blocked on an item with an open request, member blocked from creating items.

## Loan lifecycle

### Prompt
Used Claude to draft the loan service, routes and templates: member requests, librarian issues, returns
and marks lost, with a transition table, a single-open-loan check, row locking, and a history event for
every change.

### What you got
A loan service with the allowed moves (Requested to Issued; Issued to Returned or Lost), clear 409 errors
for anything else, a catalogue status that shows Lost items, and loan pages with a timeline.

### What you corrected
Nothing needed after testing: request, duplicate request, issue, illegal repeat, return, lost, and a member blocked from librarian actions.

## Loans list and custodians

### Prompt
Used Claude to learn how to draft : text search over item title and borrower, filters for status,
item and borrower, sorting, and pages with a total count, all done in the database query. Also drafted
adding and removing custodians on the item page.

### What you got
A search service (sort columns from a fixed list, search text escaped, a count before paging), a loans
list page, and custodian add/remove with checks. I also asked for clarification on one unclear edit to
the item detail route, and got the full function.


## Bulk actions and CSV

### Prompt
Used Claude to learn how to draft bulk return (several loans at once with a report per loan), CSV import of items (valid rows saved, a report of failed rows with reasons), and CSV export of items currently out.

### What you got
A bulk service and routes: each loan returned separately, row-by-row import checks with a savepoint per row, an export with borrower and due date, and result pages.


## Dashboard and alerts

### Prompt
Used Claude to draft:
* a dashboard with four cards, a separate route that shows rows for “overdue and not returned yet”.
* an alert dismissals page.

### What you got
* The dashboard card shows the right numbers after manual loan changes, and the overdue count includes stale loans. I later added manual “Mark overdue” and “Mark returned” buttons on the loan detail page.
* I implemented dismissals in the database as requested, and tested that both a single dismissal and multiple dismissals from the dashboard and loans list worked.

### What you corrected
* My first dashboard SQL returned a single row for each user with active loans, so I revised it to return one row per active loan (not per user).
* The dismiss logic initially failed because the table name was plural (“dismissals” vs “dismissal”). I fixed the route and test by hand.
