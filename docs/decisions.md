# Decisions

## Decision 1

- **Chose:** Server-rendered Jinja2 pages with plain HTML forms, served by FastAPI.
- **Rejected:** A React/Vite single-page app with a separate API.
- **Why:** One app to build and deploy, no CORS or API layer, and I can explain every line.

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

- **Chose**: signed session cookie login.
- **Rejected**: JWT tokens in the browser.
- **Why**: with server-rendered pages, a cookie is simpler, and permissions are checked on the server on every request.
