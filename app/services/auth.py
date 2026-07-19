from pydantic import EmailStr
from sqlmodel import select

from fastapi.exceptions import HTTPException

from app.dependencies import SessionDep
from app.models.auth import Role, User
from app.services.profile import create_profile


def create_user(
    *,
    username: str,
    email: EmailStr,
    hashed_password: str,
    session: SessionDep
) -> User:
    user = User(
        username=username,
        email=email,
        password=hashed_password
    )
    session.add(user)
    session.flush()

    create_profile(user=user, session=session)

    session.commit()
    session.refresh(user)

    return user


def assign_role(
    session: SessionDep,
    user: User,
    role_name: str
):
    role = session.exec(
        select(Role).where(Role.name == role_name)
    ).first()

    if role is None:
        raise HTTPException(
            status_code=404,
            detail="Role not found"
        )
    if role_name not in user.roles:
        user.roles.append(role)
        session.commit()