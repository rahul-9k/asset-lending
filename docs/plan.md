# Plan

## How I broke the work into sessions
1. Repo, FastAPI skeleton, database connection, models.
2. Seed data, login/logout, role guard.
3. Catalogue: create, edit, archive, restore.
4. Loan lifecycle and history events.
5. Loans list (search, filter, sort, pagination) and custodians.
6. Bulk return, CSV import and export.
7. Dashboard and alerts.
8. Tests, docs, polish, deployment checks.

## Build order and why
Data model and login first because everything depends on them. Loan rules before the list and
dashboard, since those read loan data. Deploy early to find hosting problems. Docs written as I go.

## Estimated vs actual
Estimates: 1.5h, 1.5h, 1.5h, 2h, 2h, 1.5h, 1.5h, 2h. Actual: