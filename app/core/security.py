from datetime import timedelta, datetime, timezone
import hashlib
import jwt
from pwdlib import PasswordHash
from pydantic import EmailStr
from itsdangerous import URLSafeTimedSerializer, BadTimeSignature, SignatureExpired
from sqlmodel import select
from fastapi import status
from fastapi.exceptions import HTTPException

from app.core.config import settings
from app.dependencies import SessionDep
from app.models.auth import User, UserPublic

hasher = PasswordHash.recommended()
DUMMY_PASSWORD = hasher.hash("DUMMYPASSWORD")


token_algo = URLSafeTimedSerializer(
    settings.SECRET_KEY,
    salt='Email_Verification_&_Forgot_password'
)


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hasher.verify(plain_password, hashed_password)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_token(email: EmailStr):
    _token = token_algo.dumps(email)
    return _token


def verify_token(token: str):
    try:
        email = token_algo.loads(token, max_age=1800)
    except SignatureExpired:
        return None
    except BadTimeSignature:
        return None
    return {"email": email, 'check': True}


def authenticate(username: str, password: str, session: SessionDep) -> UserPublic:
    user = session.exec(
        select(User).where(User.username == username)
    ).first()

    if user is None:
        verify_password(password, DUMMY_PASSWORD)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not verify_password(password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    return user


def _create_token(data: dict[str, str], token_type: str, expire_date: timedelta):
    payload = data.copy()
    payload.update({'exp': datetime.now(timezone.utc) + expire_date})
    payload.update({'type': token_type})

    return jwt.encode(payload, settings.SECRET_KEY, settings.ALGORITHM)


def create_access_token(data: dict[str, str]) -> str:
    expire_date = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return _create_token(data, 'access', expire_date)


def create_refresh_token(data: dict[str, str]) -> str:
    expire_date = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return _create_token(data, 'refresh', expire_date)