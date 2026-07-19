import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Request, UploadFile, status
from fastapi.exceptions import HTTPException
from sqlmodel import select

from app.core.config import settings
from app.dependencies import SessionDep, get_current_active_user
from app.models.auth import User
from app.models.profile import UserProfile, UserProfilePublic, UserProfileRead, UserProfileUpdate
from app.services.storage import ObjectStorage

router = APIRouter(
    prefix="/me",
    tags=["profile"],
)


@router.get("/", response_model=UserProfileRead)
async def profile(
    request: Request,
    session: SessionDep,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    user_profile = session.exec(
        select(UserProfile).where(UserProfile.user_id == current_user.id)
    ).first()

    if user_profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    avatar_url = None
    if user_profile.avatar:
        avatar_url = (
            f"{settings.S3_ENDPOINT_URL}/{settings.S3_BUCKET_NAME}/{user_profile.avatar}"
        )

    return {
        **user_profile.model_dump(),
        "avatar": avatar_url,
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "last_login": current_user.last_login,
            "is_active": current_user.is_active,
            "created_at": current_user.created_at,
        },
    }


@router.put("/", response_model=UserProfilePublic, status_code=status.HTTP_200_OK)
async def update_profile(
    body: UserProfileUpdate,
    session: SessionDep,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    user_profile = session.exec(
        select(UserProfile).where(UserProfile.user_id == current_user.id)
    ).first()

    if user_profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    profile_data = body.model_dump(exclude_unset=True)
    user_profile.sqlmodel_update(profile_data)

    session.add(user_profile)
    session.commit()
    session.refresh(user_profile)

    return user_profile


@router.post("/avatar/")
async def upload_avatar(
    avatar: UploadFile,
    session: SessionDep,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    user_profile = session.exec(
        select(UserProfile).where(UserProfile.user_id == current_user.id)
    ).first()

    if user_profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    if avatar.content_type not in settings.ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type",
        )

    extension = settings.ALLOWED_CONTENT_TYPES[avatar.content_type]
    filename = (
        f"fastapi/images/"
        f"{current_user.id}_"
        f"{secrets.token_hex(16)}"
        f"{extension}"
    )

    storage = ObjectStorage()

    if user_profile.avatar:
        storage.delete(user_profile.avatar)

    path = storage.upload(avatar.file, filename, avatar.content_type)

    user_profile.avatar = path

    session.add(user_profile)
    session.commit()
    session.refresh(user_profile)

    return {
        "avatar": f"{settings.S3_ENDPOINT_URL}/{settings.S3_BUCKET_NAME}/{user_profile.avatar}",
    }


@router.delete("/avatar/", status_code=status.HTTP_204_NO_CONTENT)
async def delete_avatar(
    session: SessionDep,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    user_profile = session.exec(
        select(UserProfile).where(UserProfile.user_id == current_user.id)
    ).first()

    if user_profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    if user_profile.avatar:
        ObjectStorage().delete(user_profile.avatar)
        user_profile.avatar = None
        session.commit()
