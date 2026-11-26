# Architecture

(Short draft; expanded once login and loans work.)

## Moving pieces and how they talk
A browser talks to one FastAPI app. Routes handle URLs and call service functions that hold the
business rules. The services use SQLAlchemy to read and write a Postgres database.

## Where each piece runs
The app runs on Render and the database on Supabase (planned). Secrets are in environment variables.

## Request path for one action


## What I decided not to build
