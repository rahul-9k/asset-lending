# Architecture

## What are the moving pieces, and how do they talk to each other?
- **Browser:** shows server-rendered HTML pages and sends plain form posts. There is no JavaScript framework.
- **FastAPI app:** the only server. Routes read the request and call the guards; they hold no business rules.
- **Guards (dependencies.py):** read the signed session cookie, load the user, and refuse with 401 (not
  logged in) or 403 (not a librarian) before any route code runs.
- **Services (app/services):** all the rules: allowed loan moves, one open loan per item, archive rules,
  validation, and writing history events.
- **PostgreSQL:** stores everything and backs up key rules (unique codes, foreign keys, and a partial
  unique index that allows only one open loan per item).

The browser talks to FastAPI over HTTP, FastAPI talks to Postgres through SQLAlchemy.

## Where does each piece run?
FastAPI runs on Render's free tier, which sleeps when idle, so the first request after a pause can take about a minute. Postgres runs on Supabase's free tier, reached through its session pooler. Locally, uvicorn runs the app against the same Supabase database. Secrets (database URL, session key) are in environment variables, never in the repo.

## Request path: a librarian issues a requested loan
1. The librarian submits the Issue form, sending POST /loans/{id}/issue with the session cookie.
2. The session middleware reads the cookie, and `librarian_required` loads the user and checks the role.
   A member gets a 403 here.
3. The route calls `issue_loan` in the loan service.
4. The service loads the loan with a row lock, so two clicks cannot act on it at once, then checks
   the move is allowed (Requested to Issued). Otherwise it raises an error with an explanation.
5. It sets status, issued time and due date, and adds a history event with the actor and note.
6. The commit saves both changes together, and the route redirects to the loan page, which reads
   the loan and its timeline back from Postgres.

## What did I decide not to build, and why?
- A JavaScript front end: server-rendered pages are simpler to build and explain.
- A migration tool: tables come from create_all, which is enough for a project this size.
- Cancel or reject for a requested loan: the brief allows only the listed moves.
- The optional stretch ideas (reservations, fees, email reminders and so on): the ten goals come first.
- A background job for overdue loans: overdue is computed whenever a loan is viewed, so nothing needs to run on a schedule.
- A database trigger to block edits to the history table: the application has no edit or delete code for it.