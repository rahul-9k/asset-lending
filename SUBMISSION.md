# Submission

Fill this in and commit it. This is the first file we open.

## Links

- **GitHub repository:** (https://github.com/rahul-9k/asset-lending)
- **Live application:**  (https://asset-lending-cab3.onrender.com/)

## Notes for the reviewer

- The app runs on Render's free tier, which sleeps when idle, so the first request can take up to a minute. After that it is quick.
- The database is on Supabase's free tier, reached through its session pooler. If the first page shows an error, wait a few seconds and reload.
- The database is seeded with 5 users, 15 items and loans in every state (requested, issued, overdue, returned, lost). Overdue alerts and the dashboard chart have data from the start.
- To run locally: create a virtual environment, `pip install -r requirements.txt`, put `DATABASE_URL` and `SECRET_KEY` in a `.env` file, run `python seed.py` (this wipes and reseeds the tables), then `uvicorn app.main:app --reload`.
- Tests: `pytest`. They run against the real database inside a transaction that is rolled back, so demo data is not touched.
- Things I deliberately did not build are listed in `docs/architecture.md` and `docs/plan.md`.

## Demo credentials

| Role | Email | Password |
|------|-------|----------|
| Librarian | librarian@example.com | password123 |
| Librarian | librarian2@example.com | password123 |
| Member | member@example.com | password123 |
| Member | member2@example.com | password123 |
| Member | member3@example.com | password123 |

## Stack

| Layer | What you used | Why |
|-------|---------------|-----|
| Frontend | Server-rendered Jinja2 pages with plain HTML forms, and Chart.js (from a CDN) for one chart | One app to build and deploy, no separate API layer, and every line is easy for me to explain |
| Backend | Python, FastAPI, SQLAlchemy; rules live in a services layer and routes stay thin | I already know FastAPI, and a services layer keeps the loan rules in one testable place |
| Database | PostgreSQL on Supabase | Real constraints: a partial unique index allows only one open loan per item, and row locks stop two clicks acting on one loan |
| Hosting | Render (app) and Supabase (database), both free tiers | Free, simple, and the app and database deploy separately |

## Goal checklist

Mark each honestly. Partial is fine — say what is partial.

| # | Goal | Status | Notes |
|---|------|--------|-------|
| 1 | Accounts and roles | Done | Email and password login with a signed session cookie. Roles are checked on the server by guard functions on every route; tests confirm a member gets 403 on librarian actions. |
| 2 | Catalogue items | Done | Create, edit, archive and restore. Archiving hides the item but keeps its loans. Archiving is refused while an item has an open loan. Codes are unique and stored in uppercase. |
| 3 | Loans | Done | Members request, librarians can also lend directly. The item page lists every loan (members see only their own). |
| 4 | Loan lifecycle with rules | Done | Only the moves in the brief are allowed, and anything else returns an explanatory error. Overdue is computed, never stored. One open loan per item is enforced in code and by a database index. A request cannot be cancelled, because the brief has no such move. |
| 5 | Custodians | Done | Many-to-many, added and removed on the item page, plus a "My custodian items" view for each librarian. |
| 6 | Finding loans | Done | Search, filters (including computed Overdue), sorting and pagination with a total count are all done in the SQL query, 10 per page. |
| 7 | Bulk actions and CSV | Done | Bulk return gives a per-loan report. CSV import saves valid rows and reports each failed row with the reason. Export lists every issued loan with borrower and due date. |
| 8 | Dashboard | Done | Four headline numbers, loans by status and by custodian, and returns per week for the last 8 weeks. |
| 9 | History you cannot rewrite | Partial | Every change adds a history line with who, when and a note, and the app has no edit or delete code for it. The database itself does not block a direct edit; a trigger would be the next step. |
| 10 | Overdue alerts | Done | Alerts page with a count badge in the navigation. Dismissal is stored per loan, so a new loan of the same item raises a new alert. A test covers this. |

## How much time did you actually spend?

About 17.5 hours in total spread over 7 days, a little over the 12-hour guide: roughly 2.5h setup and models, 1.5h seed data and login, 1h catalogue, 2.5h loans, 2h search and custodians, 1.5h bulk actions, 2.5h dashboard and alerts, and 4h for tests, docs and final checks. The biggest overruns were setup (editor and Python environment) and the dashboard (template errors). Per-session numbers are in `docs/plan.md`.

## What would you do next, with another 12 hours?

- Add a database trigger so history rows can't be edited even by a direct query, and add a way to cancel or reject a stale request (agreeing that with the owners, since the brief lists no such move).
- Switch from create_all to proper migrations, and add a trigram or full-text index for the loans search.
- Improve the look of the pages, which are plain on purpose.
- Add the stretch ideas that fit best: email reminders before due dates and renewal requests.

## What are you least happy with in this codebase, and why?

- History immutability is only enforced by the app, not by the database, so it would not survive someone editing the table directly.
- A request that nobody acts on blocks its item until a librarian issues it, because the brief has no cancel move.
- The loans search and offset paging would slow down at much larger sizes, and the dashboard and alert badge run several queries on every page load.