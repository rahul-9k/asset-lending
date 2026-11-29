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
Estimates: 1.5h, 1.5h, 1.5h, 2h, 2h, 1.5h, 1.5h, 2h.

| Session | Estimated | Actual | Note |
|---|---|---|---|
| 1. Repo, skeleton, database, models | 1.5h | 2.5h | Ran over: switched editors, fixed a Python environment mix-up, and found the one-open-loan index was missing from the first draft of the models. |
| 2. Seed data, login/logout, role guard | 1.5h | 1.5h | On estimate. |
| 3. Catalogue | 1.5h | 1h | Faster than expected because the service/route pattern was already set. |
| 4. Loan lifecycle and history | 2h | 2.5h | Half an hour over. |
| 5. Loans list and custodians | 2h | 2h  | |
| 6. Bulk return, CSV | 1.5h | 1.5h | |
| 7. Dashboard and alerts | 1.5h | 2.5h | An hour over: template errors (chart data, a missing filter, an unregistered badge function) and a dictionary key that clashed with a built-in method. |
| 8. Tests, docs, deploy checks | 2h | 4h | On tests (13 tests) and documentation. |

Total so far: 15h before session 8, so over the 12h guide. The biggest overruns were session 1 (setup), session 7 (template errors) and session 8 (testing and docs).

## What I cut
Nothing from the ten goals. Not built: cancelling or rejecting a request (the brief allows only the listed moves, see decisions.md), a database trigger to block edits to the history table (it is protected by having no edit or delete code), and all the stretch ideas.