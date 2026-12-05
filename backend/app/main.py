from __future__ import annotations

import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import get_settings
from app.db import SessionLocal
from app.routers import admin, assistant, auth, collection, evidence, public, recordings, reports_intake


def create_app() -> FastAPI:
    app = FastAPI(
        title="SafeVoice API",
        version="1.0.0",
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
    )

    settings = get_settings()
    allowed_origins = ["http://localhost:3000", "https://localhost"]
    public_origin = settings.public_base_url.strip().rstrip("/")
    if public_origin and public_origin not in allowed_origins:
        allowed_origins.append(public_origin)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        path = request.url.path
        if not path.startswith("/api/v1/public") and path not in ("/api/v1/healthz", "/api/v1/readyz"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        req_id = getattr(request.state, "request_id", "unknown")
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            413: "PAYLOAD_TOO_LARGE",
            415: "UNSUPPORTED_MEDIA_TYPE",
            429: "RATE_LIMITED",
        }
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": code_map.get(exc.status_code, "HTTP_ERROR"),
                    "message": str(exc.detail),
                    "request_id": req_id,
                    "details": [],
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        req_id = getattr(request.state, "request_id", "unknown")
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "The request could not be processed.",
                    "request_id": req_id,
                    "details": [{"loc": e.get("loc"), "msg": e.get("msg")} for e in exc.errors()],
                }
            },
        )

    @app.get("/api/v1/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/api/v1/readyz")
    def readyz():
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return {"status": "ready"}

    prefix = "/api/v1"
    app.include_router(auth.router, prefix=prefix)
    app.include_router(public.router, prefix=prefix)
    app.include_router(assistant.router, prefix=prefix)
    app.include_router(reports_intake.router, prefix=prefix)
    app.include_router(collection.router, prefix=prefix)
    app.include_router(evidence.router, prefix=prefix)
    app.include_router(admin.router, prefix=prefix)
    app.include_router(recordings.router, prefix=prefix)

    return app


app = create_app()
