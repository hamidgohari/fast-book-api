from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.config import limiter, settings
from app.routers import admin, auth, books, profile

UPLOADS_DIR = Path("uploads")
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

API_DESCRIPTION = """
FastAPI Book Management API with JWT authentication, role-based access control,
and PostgreSQL persistence.

## Features

- User registration with email verification
- JWT access and refresh tokens with rotation
- Password reset and change flows
- Book CRUD with ownership checks
- User profiles with S3-compatible avatar uploads
- Admin user management endpoints
"""

OPENAPI_TAGS = [
    {"name": "auth", "description": "Registration, login, tokens, and password flows."},
    {"name": "books", "description": "Create, read, update, and delete books."},
    {"name": "profile", "description": "Authenticated user profile and avatar management."},
    {"name": "admin", "description": "Admin-only user management endpoints."},
    {"name": "users", "description": "Admin user listing and updates."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Fast Book API",
    description=API_DESCRIPTION,
    version="1.0.0",
    summary="Production-ready FastAPI book management REST API",
    contact={
        "name": "Fast Book API",
        "url": "https://github.com/hamidgohari/fast-book-api",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
    openapi_tags=OPENAPI_TAGS,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.include_router(auth.router)
app.include_router(books.router)
app.include_router(profile.router)
app.include_router(admin.router)

app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")


@app.get("/", tags=["health"])
async def root():
    return {
        "name": "Fast Book API",
        "description": "FastAPI book management REST API",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok", "debug": settings.DEBUG}
