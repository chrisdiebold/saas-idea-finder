"""The localhost web app: the review screens, settings, and a status page."""

from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from ideafinder.settings import get_settings
from ideafinder.status import get_status
from ideafinder.web.routes import activity as activity_routes
from ideafinder.web.routes import briefings as briefing_routes
from ideafinder.web.routes import eval as eval_routes
from ideafinder.web.routes import ideas as idea_routes
from ideafinder.web.routes import settings as settings_routes
from ideafinder.web.routes import validation as validation_routes
from ideafinder.web.routes import week as week_routes
from ideafinder.web.templating import templates, with_message

app = FastAPI(title="SaaS Idea Finder", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(idea_routes.router)
app.include_router(briefing_routes.router)
app.include_router(validation_routes.router)
app.include_router(week_routes.router)
app.include_router(settings_routes.router)
app.include_router(eval_routes.router)
app.include_router(activity_routes.router)


def _back(request: Request) -> str:
    """The page the form was submitted from (this app only), without its old message."""
    referer = urlsplit(request.headers.get("referer", ""))
    if referer.netloc and referer.netloc != request.url.netloc:
        return "/"
    query = urlencode([(k, v) for k, v in parse_qsl(referer.query) if k not in ("msg", "error")])
    path = (referer.path or "/") + (f"?{query}" if query else "")
    return path + (f"#{referer.fragment}" if referer.fragment else "")


def _error(request: Request, error: str, status: int) -> HTMLResponse | RedirectResponse:
    """After a form, go back to it with the message; otherwise show it on a page."""
    if request.method == "POST":
        return RedirectResponse(with_message(_back(request), error=error), status_code=303)
    return templates.TemplateResponse(request, "error.html", {"what": error}, status_code=status)


@app.exception_handler(RequestValidationError)
async def invalid_form(request: Request, exc: RequestValidationError):
    fields = sorted({str(e["loc"][-1]).replace("_", " ") for e in exc.errors()})
    return _error(request, f"Check the form: {', '.join(fields)} is missing or not valid.", 422)


@app.exception_handler(Exception)
async def crashed(request: Request, exc: Exception):
    # Starlette still logs the traceback after this returns.
    return _error(
        request,
        f"Something went wrong ({type(exc).__name__}: {str(exc)[:200]}). "
        "The details are in the terminal running the app.",
        500,
    )


# Plain `def` routes: status checks use blocking database calls, so FastAPI runs them in a thread.
@app.get("/healthz")
def healthz() -> dict:
    status = get_status(get_settings())
    return {
        "ok": not status.problems,
        "problems": status.problems,
        "database": {
            "reachable": status.database.reachable,
            "up_to_date": status.database.up_to_date,
            "revision": status.database.current_revision,
        },
        "queues": {q.queue: q.alive for q in status.queues},
    }
