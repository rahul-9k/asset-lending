# Decisions

## Decision 1

- **Chose:** Server-rendered Jinja2 pages with plain HTML forms, served by FastAPI.
- **Rejected:** A React/Vite single-page app with a separate API.
- **Why:** One app to build and deploy, no CORS or API layer, and I can explain every line.
- **Later reversed:** My first plan, from early planning, was HTMX for the pages, Alembic for migrations and a database trigger to block edits to the history table. Before building I dropped all three. I wanted code I could explain line by line in the time I had, so I moved to plain Jinja forms and create_all, and enforce "history is never edited" in the app code instead (it has no edit or delete code).

## Decision 2

- **Chose:** Postgres on Supabase.
- **Rejected:** SQLite.
- **Why:** I need real database constraints, and free hosts do not keep local files permanently.

## Decision 3

- **Chose:** Create tables with create_all() and a seed script.
- **Rejected:** A migration tool (Alembic).
- **Why:** Fewer moving parts for a 12-hour project. Tradeoff: schema changes mean dropping and
  recreating tables, which is fine while there is only demo data.

## Decision 4

- **Chose:** Overdue is computed (status is issued and due_at is in the past), never stored.
- **Rejected:** An "overdue" status column updated by a background job.
- **Why:** A stored value would go stale, and the brief says it must be computed when viewed.

## Decision 5

- **Chose:** A partial unique index in the database so an item can have only one open loan,
  plus a friendly check in the service code.
- **Rejected:** Only checking in application code.
- **Why:** Two requests at the same moment could both pass an app-only check. The database
  rejects the second one.

## Decision 6 
- **Chose:** Signed session cookie login.
- **Rejected:** JWT tokens in the browser.
- **Why:** With server-rendered pages a cookie is simpler, and permissions are checked on the server on every request.

## Decision 7
- **Chose:** Item codes uppercased on save, and archiving refused while an item has an open loan.
- **Rejected:** Case-sensitive codes; allowing archive of an item that is out.
- **Why:** "cam-001" and "CAM-001" would look like different items, and an archived item could still be out on loan.

## Decision 8
- **Chose:** Members see only their own loans on an item page; librarians see all.
- **Rejected:** Showing every loan to everyone.
- **Why:** The brief says members view only their own loans.

## Decision 9
- **Chose:** Only the moves in the brief (Requested to Issued; Issued to Returned or Lost), no cancel or reject for requests.
- **Rejected:** Adding a cancel/reject action.
- **Why:** The brief says every other move must be refused. Tradeoff: a stale request blocks the item until a librarian issues it.

## Decision 10
- **Chose:** An item with a Lost loan cannot be loaned again and shows as Lost.
- **Rejected:** Showing it as Available after a loss.
- **Why:** The scenario's problem was missing items still showing available.

## Decision 11
- **Chose:** Check for an open loan in code first, with row locks, and let the database index catch simultaneous requests.
- **Rejected:** App-code check only.
- **Why:** Two requests at the same moment could both pass an app check.

## Decision 12
- **Chose:** Search, filter, sort and paging in one SQL query, with sort columns from a fixed list and wildcard characters escaped in search text.
- **Rejected:** Loading all loans and filtering in the browser; passing the sort name straight into the query.
- **Why:** The brief forbids client-side filtering, and a fixed list stops bad input from changing the query.

## Decision 13
- **Chose:** LIMIT/OFFSET pages with a total count.
- **Rejected:** Cursor (keyset) paging.
- **Why:** The brief needs a total and page numbers, and offset paging is simpler to explain.

## Decision 14
- **Chose:** Bulk return handles each loan on its own and saves each one separately, then reports per loan.
- **Rejected:** All-or-nothing (cancel everything if one fails).
- **Why:** The brief wants a per-loan report of what succeeded and what was rejected.

## Decision 15
- **Chose:** CSV import validates row by row (missing fields, duplicates in the file, codes already in the catalogue), uses a savepoint per row, and imports every valid row. Exports prefix risky cell text with an apostrophe, and uploads are limited to 1 MB and 1000 rows.
- **Rejected:** Rejecting the whole file on the first bad row; writing raw text into the export.
- **Why:** The brief wants valid rows imported with a per-row report, and a title starting with "=" could run as a formula in Excel.

## Decision 16
- **Chose:** A dismissal is a row tied to one loan id, and the alert list is "issued, past due, no dismissal for this loan".
- **Rejected:** A "dismissed" flag on the item.
- **Why:** The alert must come back on a new loan of the same item, and a per-loan row does that with no extra code.

## Decision 17
- **Chose:** Weeks start Monday (UTC); the database groups returns by week and empty weeks are filled with zero in code. "Total catalogue items" excludes archived items. The dashboard is visible to every logged-in user.
- **Rejected:** Local-time weeks; counting archived items; librarians-only dashboard.
- **Why:** UTC keeps results the same on any server, the default catalogue hides archived items, and the brief says anyone should see what is out.

## Decision 18

- **Chose:** Tests run against the real Postgres inside a transaction that is rolled back at the end.
- **Rejected:** An in-memory SQLite database for tests.
- **Why:** The one-open-loan index and row locks should behave the way they do in production, and demo data stays untouched. Tradeoff: tests need the network and take about 30 seconds.