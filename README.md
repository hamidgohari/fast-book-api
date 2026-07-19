# Fast Book API

[![FastAPI](https://img.shields.io/badge/FastAPI-0.137-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLModel](https://img.shields.io/badge/SQLModel-ORM-009688?style=flat)](https://sqlmodel.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A **FastAPI book management REST API** with JWT authentication, role-based access control (RBAC), PostgreSQL, Alembic migrations, email verification, and S3-compatible avatar uploads.

> Keywords: `fastapi`, `fastapi-project`, `book-management-api`, `rest-api`, `jwt-authentication`, `rbac`, `postgresql`, `sqlmodel`, `alembic`, `python-backend`, `openapi`, `swagger`

---

## Why this project?

This repository is a practical **FastAPI example project** for building a secure backend around books and user accounts. It demonstrates patterns commonly used in production Python APIs:

- OAuth2 password flow with JWT access and refresh tokens
- Permission-based authorization on book endpoints
- Database migrations with Alembic
- Background email tasks for verification and password reset
- Object storage integration for profile avatars

Use it as a starter template, portfolio project, or reference when searching for **FastAPI CRUD + auth** implementations.

---

## Features

### Authentication & security
- User registration with email confirmation
- Login with JWT access token and refresh token
- Refresh token rotation and logout (token revocation)
- Password forget, reset, and authenticated password change
- Rate limiting on register and login endpoints
- Argon2 password hashing via `pwdlib`

### Book management
- List books with optional title/author filters and pagination
- Create, update, and delete books
- Ownership checks on update/delete
- Permission-based access (`book.read`, `book.create`, etc.)

### User profiles
- Auto-created profile on registration
- Update profile fields (name, phone)
- Upload and delete avatar images to S3-compatible storage

### Admin panel
- List and view users
- Update user records
- Toggle user active status

### Developer experience
- Interactive OpenAPI docs at `/docs`
- ReDoc at `/redoc`
- Health check at `/health`
- Seed script for roles and permissions

---

## Tech stack

| Layer | Technology |
|-------|------------|
| Framework | [FastAPI](https://fastapi.tiangolo.com/) |
| Server | [Uvicorn](https://www.uvicorn.org/) |
| ORM | [SQLModel](https://sqlmodel.tiangolo.com/) / [SQLAlchemy 2](https://www.sqlalchemy.org/) |
| Database | [PostgreSQL](https://www.postgresql.org/) |
| Migrations | [Alembic](https://alembic.sqlalchemy.org/) |
| Auth | [PyJWT](https://pyjwt.readthedocs.io/), OAuth2 Bearer |
| Password hashing | [pwdlib](https://pwdlib.readthedocs.io/) (Argon2) |
| Email | [fastapi-mail](https://sabuhish.github.io/fastapi-mail/) |
| Storage | [boto3](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html) (S3-compatible) |
| Rate limiting | [SlowAPI](https://slowapi.readthedocs.io/) |
| Settings | [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) |

---

## Project structure

```text
fast-book-api/
├── alembic/                 # Database migrations
├── app/
│   ├── core/                # Config, database, security
│   ├── models/              # SQLModel table models
│   ├── routers/             # FastAPI route handlers
│   ├── schemas/             # Request/response schemas
│   ├── services/            # Business logic helpers
│   ├── dependencies.py      # Auth and DB dependencies
│   ├── main.py              # FastAPI application entry point
│   ├── permissions.py       # Permission definitions
│   ├── roles.py             # Role-to-permission mapping
│   └── seed.py              # Seed roles and permissions
├── .env.example
├── alembic.ini
├── requirements.txt
└── README.md
```

---

## Quick start

### 1. Clone the repository

```bash
git clone https://github.com/hamidgohari/fast-book-api.git
cd fast-book-api
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` with your PostgreSQL, SMTP, and S3 credentials.

### 5. Run database migrations

```bash
alembic upgrade head
```

### 6. Seed roles and permissions

```bash
python -m app.seed
```

### 7. Start the API server

```bash
uvicorn app.main:app --reload
```

Open the interactive docs:

- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## API overview

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `POST` | `/auth/register/` | Register a new user | Public |
| `GET` | `/auth/confirm/{token}/` | Confirm email address | Public |
| `POST` | `/auth/login/` | Login and receive JWT tokens | Public |
| `POST` | `/auth/logout/` | Revoke refresh token | Bearer |
| `POST` | `/auth/refresh/` | Refresh access token | Public |
| `POST` | `/auth/password-forget/` | Request password reset email | Public |
| `POST` | `/auth/password-reset/` | Reset password with token | Public |
| `POST` | `/auth/password-change/` | Change password while logged in | Bearer |
| `GET` | `/books/` | List books (filter + pagination) | Bearer + `book.read` |
| `GET` | `/books/{id}/` | Get book details | Public |
| `POST` | `/books/` | Create a book | Bearer + `book.create` |
| `PUT` | `/books/{id}/` | Update owned book | Bearer + `book.update` |
| `DELETE` | `/books/{id}/` | Delete owned book | Bearer + `book.delete` |
| `GET` | `/me/` | Get current user profile | Bearer |
| `PUT` | `/me/` | Update profile | Bearer |
| `POST` | `/me/avatar/` | Upload avatar | Bearer |
| `DELETE` | `/me/avatar/` | Delete avatar | Bearer |
| `GET` | `/admin/users/` | List all users | Admin |
| `PUT` | `/admin/users/{id}/` | Update user | Admin |
| `POST` | `/admin/users/status/{id}/` | Toggle user active status | Admin |
| `GET` | `/health` | Health check | Public |

---

## Roles and permissions

Default roles are defined in `app/roles.py`:

| Role | Permissions |
|------|-------------|
| `admin` | All permissions |
| `user` | Book CRUD + profile read/update |
| `support` | User read/update + profile read |

Run `python -m app.seed` after migrations to populate roles and permissions.

---

## Environment variables

See [`.env.example`](.env.example) for the full list. Required values:

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Secret key for JWT and signed tokens |
| `DB_*` | PostgreSQL connection settings |
| `MAIL_*` | SMTP server credentials |
| `S3_*` | S3-compatible object storage settings |
| `BASE_URL` | Public API base URL for email links |

---

## Database migrations

Create a new migration after model changes:

```bash
alembic revision --autogenerate -m "describe your change"
alembic upgrade head
```

---

## GitHub topics (recommended)

Add these topics to improve discoverability in FastAPI project searches:

`fastapi` `python` `rest-api` `postgresql` `sqlmodel` `jwt` `authentication` `rbac` `alembic` `book-management` `openapi` `backend` `api` `crud` `s3`

---

## Contributing

Contributions are welcome. Please open an issue or pull request with a clear description of the change.

---

## License

This project is licensed under the [MIT License](LICENSE).
