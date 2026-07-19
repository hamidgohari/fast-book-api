import jwt
from typing import Annotated
from datetime import datetime, timedelta, timezone
from sqlmodel import select
from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from fastapi.exceptions import HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.core.config import limiter
from app.core.config import settings
from app.dependencies import SessionDep, get_current_active_user
from app.models.auth import RefreshToken, UserPublic, User, PasswordResetToken
from app.core.security import create_access_token, create_refresh_token, create_token, hash_password, hash_token, verify_password, verify_token, authenticate
from app.services.auth import assign_role, create_user
from app.services.email_confirmation import send_email
from app.schemas.auth import LogoutRequest, PasswordChangeRequest, PasswordForgetRequest, PasswordResetRequest, RefreshTokenRequest, RegisterRequest, Token


router = APIRouter(
    prefix="/auth",
    tags=['auth']
)


@router.post("/register/", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(
    request: Request,
    body: RegisterRequest,
    session: SessionDep,
    background_tasks: BackgroundTasks
):
    username = body.username
    password = body.password
    email = body.email

    username_exists = session.exec(
        select(User).where(User.username == username)
    ).first()

    if username_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )

    email_exists = session.exec(
        select(User).where(User.email == email)
    ).first()

    if email_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists"
        )

    hashed_password = hash_password(password)

    new_user = create_user(
        username=username,
        email=email,
        hashed_password=hashed_password,
        session=session
    )

    assign_role(session, new_user, "user")

    token = create_token(email)
    confirmation_url = f"{settings.BASE_URL}/auth/confirm/{token}/"

    html = f"""
        <p>Please click link below</p>
        <a href={confirmation_url} target="_blank">{confirmation_url}</a>
    """

    background_tasks.add_task(
        send_email,
        email,
        "Email Confirmation",
        html
    )

    return new_user


@router.get("/confirm/{token}/", status_code=status.HTTP_202_ACCEPTED)
async def confirm_mail(token: str, session: SessionDep):
    token_data: dict = verify_token(token)

    if token_data is None:
        raise HTTPException(
            status_code=status.HTTP_406_NOT_ACCEPTABLE,
            detail="Token for Email Verification has expired."
        )

    email = token_data.get('email')

    user = session.exec(
        select(User).where(User.email == email)
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already verified"
        )

    user.is_active = True
    session.add(user)
    session.commit()
    session.refresh(user)

    return {"message": "User verified"}



@router.post("/login/", status_code=status.HTTP_200_OK)
@limiter.limit("5/minute")
async def login(
    request: Request,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep
) -> Token:
    username = form_data.username
    user = authenticate(username, form_data.password, session)

    access_token = create_access_token({'sub': username})
    refresh_token = create_refresh_token({'sub': username})

    db_refresh = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=datetime.now(timezone.utc) +
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )

    session.add(db_refresh)
    session.commit()
    session.refresh(db_refresh)

    return {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'Bearer'
    }


@router.post("/logout/", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    body: LogoutRequest,
    session: SessionDep,
    current_user: Annotated[User, Depends(get_current_active_user)]
):
    hashed_token = hash_token(body.refresh_token)

    db_token: RefreshToken | None = session.exec(
        select(RefreshToken).where(
            RefreshToken.token_hash == hashed_token,
            RefreshToken.user_id == current_user.id
        )
    ).first()

    if db_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    if db_token.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token already revoked",
        )

    if db_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired",
        )

    db_token.revoked = True

    session.commit()


@router.post("/refresh/")
async def refresh_token(body: RefreshTokenRequest, session: SessionDep):
    hashed_token = hash_token(body.refresh_token)

    db_token: RefreshToken | None = session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == hashed_token)
    ).first()

    if db_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    if db_token.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token revoked"
        )

    if datetime.now(timezone.utc) > db_token.expires_at.replace(tzinfo=timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired"
        )
    try:
        payload = jwt.decode(body.refresh_token, settings.SECRET_KEY, settings.ALGORITHM)

        if payload.get('type') != 'refresh':
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        username = payload.get('sub')
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

    user = session.exec(
        select(User).where(User.username == username)
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='User not found'
        )

    access_token = create_access_token({'sub': username})

    if not settings.ROTATE_REFRESH_TOKEN:
        return {
            'access_token': access_token,
            'refresh_token': body.refresh_token,
            'token_type': 'Bearer'
        }

    db_token.revoked = True

    refresh_token = create_refresh_token({'sub': username})

    new_refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=datetime.now(timezone.utc) +
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )

    session.add(new_refresh_token)
    session.commit()
    session.refresh(new_refresh_token)

    return {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'Bearer'
    }


@router.post("/password-forget/", status_code=status.HTTP_204_NO_CONTENT)
async def password_forget(
    body: PasswordForgetRequest,
    session: SessionDep,
    background_tasks: BackgroundTasks
):
    user = session.exec(
        select(User).where(User.email == body.email)
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email not found"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )

    token = create_token(body.email)

    session.add(
        PasswordResetToken(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)
        )
    )
    session.commit()

    url = f"{settings.BASE_URL}/auth/password-reset/{token}/"

    html = f"""
        <p>Please click link below</p>
        <a href={url} target="_blank">{url}</a>
    """

    background_tasks.add_task(
        send_email,
        body.email,
        "Password reset",
        html
    )



@router.post("/password-reset/", status_code=status.HTTP_204_NO_CONTENT)
async def password_reset_confirm(
    body: PasswordResetRequest,
    session: SessionDep
):
    token_data: dict | None = verify_token(body.token)

    if token_data is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token"
        )

    token_db = session.exec(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hash_token(body.token)
        )
    ).first()

    if token_db is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token"
        )

    if token_db.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token already used",
        )

    if token_db.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token expired",
        )

    email = token_data.get('email')
    user: User | None = session.exec(
        select(User).where(User.email == email)
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )

    if body.new_password != body.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match",
        )

    user.password = hash_password(body.new_password)

    token_db.used_at = datetime.now(timezone.utc)

    refresh_tokens = session.exec(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked == False
        )
    ).all()

    for refresh_token in refresh_tokens:
        refresh_token.revoked = True

    session.add(user)
    session.commit()


@router.post("/password-change/", status_code=status.HTTP_204_NO_CONTENT)
async def password_change(
    body: PasswordChangeRequest,
    session: SessionDep,
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    if not verify_password(body.old_password, current_user.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Old password is not valid"
        )

    if verify_password(body.new_password, current_user.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from the current password",
        )

    current_user.password = hash_password(body.new_password)

    refresh_tokens = session.exec(
        select(RefreshToken).where(
            RefreshToken.user_id == current_user.id,
            RefreshToken.revoked == False
        )
    ).all()

    for token in refresh_tokens:
        token.revoked = True

    reset_tokens = session.exec(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == current_user.id,
            PasswordResetToken.used_at == None,
        )
    ).all()

    for token in reset_tokens:
        token.used_at = datetime.now(timezone.utc)

    session.add(current_user)
    session.commit()
