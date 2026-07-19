import jwt

from typing import Annotated
from collections.abc import Callable

from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from fastapi import Depends, status
from fastapi.security import OAuth2PasswordBearer
from fastapi.exceptions import HTTPException

from app.core.config import settings
from app.core.database import get_session
from app.models.auth import Role, User

SessionDep = Annotated[Session, Depends(get_session)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login/")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, settings.ALGORITHM)
        username = payload.get('sub')
        if username is None:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception

    user = session.exec(
        select(User)
        .options(
            selectinload(User.roles)
            .selectinload(Role.permissions)
        )
        .where(User.username == username)
    ).first()

    if user is None:
        raise credentials_exception

    return user


def get_current_active_user(current_user: Annotated[User, Depends(get_current_user)]):
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Inactive user'
        )
    return current_user


def get_admin_user(current_user: Annotated[User, Depends(get_current_active_user)]):
    for role in current_user.roles:
        if role.name == 'admin':
            return current_user

    raise HTTPException(
        status_code=403,
        detail="Admin permission required"
    )


def permission_required(permission: str) -> Callable:
    def dependency(
        current_user: Annotated[
            User,
            Depends(get_current_user),
        ],
    ) -> User:
        permissions = {
            perm.name
            for role in current_user.roles
            for perm in role.permissions
        }

        if permission not in permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permission: {permission}",
            )

        return current_user

    return dependency
