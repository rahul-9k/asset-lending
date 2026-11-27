# Architecture

(Short draft; expanded once login and loans work.)

## Moving pieces and how they talk
A browser talks to one FastAPI app. Routes handle URLs and call service functions that hold the
business rules. The services use SQLAlchemy to read and write a Postgres database.

## Where each piece runs
The app runs on Render and the database on Supabase (planned). Secrets are in environment variables.

## Request path: logging in
The browser posts the login form to /login. The route finds the user by email, security.verify_password
checks the hash, and the user id is stored in a signed session cookie. On every later request the guards
in dependencies.py (login_required, librarian_required) read that cookie, load the user and check the
role before the route runs.


## What I decided not to build
