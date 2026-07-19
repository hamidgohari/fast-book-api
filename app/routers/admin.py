from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.exceptions import HTTPException
from sqlmodel import select

from app.dependencies import SessionDep, get_admin_user, permission_required
from app.models.auth import User, UserPublic, UserUpdate

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_admin_user)]
)


@router.get("/users/", response_model=list[UserPublic], tags=['users'])
async def get_all_users(
    session: SessionDep,
):
    return session.exec(select(User)).all()


@router.get("/users/{user_id}/", response_model=UserPublic, status_code=200, tags=['users'])
async def get_user(user_id: int, session: SessionDep):
    user = session.exec(
        select(User).where(User.id == user_id)
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )
    
    return user


@router.put("/users/{user_id}/", response_model=UserPublic, status_code=200, tags=['users'])
async def user_update(
    user_id: int,
    body: UserUpdate,
    session: SessionDep,
    # current_user: Annotated[User, Depends(permission_required("user.update"))]
):
    user = session.exec(
        select(User).where(User.id == user_id)
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )
    
    user_data = body.model_dump(exclude_unset=True)
    user.sqlmodel_update(user_data)

    session.add(user)
    session.commit()
    session.refresh(user)

    return user


@router.post("/users/status/{user_id}/", status_code=204, tags=['users'])
async def user_trigger_status(user_id: int, session: SessionDep):
    user = session.exec(
        select(User).where(User.id == user_id)
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )
    
    if user.is_active:
        user.is_active = False
    else:
        user.is_active = True

    session.commit()