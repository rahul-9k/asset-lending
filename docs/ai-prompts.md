# AI prompts

I used AI throughout: Claude (chat) for planning and guidance, and the Google Antigravity
agent for code drafts. This log covers prompts that shaped the design or produced code;
trivial environment/setup troubleshooting is left out. I review every change before committing.

## Planning and scoping

### Prompt
Pasted the assignment brief and asked how to start, preferring Python (FastAPI or Flask),
and how to approach the architecture.

### What you got
A suggested stack (FastAPI, SQLAlchemy, Postgres, Jinja + HTMX, Alembic), a schema
sketch, a rule list (including a database index and a trigger for history), and a build order.

### What you corrected
It was heavier than I could comfortably explain. I asked for a simpler version and dropped
HTMX, Alembic and the database trigger, keeping plain Jinja forms and create_all.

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
A working models.py with the right tables, relationships and an is_overdue property. It also
added issued_at / returned_at / lost_at columns I had not asked for.

### What you corrected
It left out the partial unique index that stops two open loans on one item. I noticed it
while reviewing and added it by hand. I kept the extra timestamp columns and recorded them
as deliberate denormalisation in schema.md.