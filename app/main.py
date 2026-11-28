import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware
from app.routes import auth, pages, items, loans, bulk, alerts
from app.services.errors import ServiceError
from app.templating import templates

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is not set in .env")

app = FastAPI()
# Signed cookie sessions: the cookie holds the user id and can't be tampered with.
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY, same_site="lax")

app.include_router(auth.router)
app.include_router(pages.router)
app.include_router(items.router)
app.include_router(loans.router)
app.include_router(bulk.router)
app.include_router(alerts.router)

@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    # Not logged in -> go to the login page. Anything else -> a clear error page.
    if exc.status_code == 401:
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(
        request, "error.html",
        {"user": None, "status": exc.status_code, "message": exc.detail},
        status_code=exc.status_code,
    )

@app.exception_handler(ServiceError)
async def service_error(request: Request, exc: ServiceError):
    return templates.TemplateResponse(
        request, "error.html",
        {"user": None, "status": exc.status_code, "message": exc.message},
        status_code=exc.status_code)