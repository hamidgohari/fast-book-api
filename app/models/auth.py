from datetime import datetime, timezone

from sqlmodel import Relationship, SQLModel, Field
from pydantic import EmailStr


class UserRole(SQLModel, table=True):
    __tablename__ = "user_role"

    user_id: int = Field(
        foreign_key="user.id",
        primary_key=True,
    )

    role_id: int = Field(
        foreign_key="role.id",
        primary_key=True,
    )


class RolePermission(SQLModel, table=True):
    __tablename__ = "role_permission"

    role_id: int = Field(
        foreign_key="role.id",
        primary_key=True,
    )

    permission_id: int = Field(
        foreign_key="permission.id",
        primary_key=True
    )


class Permission(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    description: str | None = None

    roles: list["Role"] = Relationship(
        back_populates="permissions",
        link_model=RolePermission
    )


class Role(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    description: str | None = None

    users: list["User"] = Relationship(
        back_populates="roles",
        link_model=UserRole
    )

    permissions: list["Permission"] = Relationship(
        back_populates="roles",
        link_model=RolePermission
    )


class UserBase(SQLModel):
    username: str = Field(unique=True)
    email: EmailStr = Field(unique=True)
    is_active: bool = False
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    last_login: datetime | None = None


class User(UserBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    password: str

    roles: list[Role] = Relationship(
        back_populates="users",
        link_model=UserRole
    )


class UserUpdate(SQLModel):
    username: str | None = None
    email: EmailStr | None = None
    is_active: bool | None = None
    model_config = {"extra": "forbid"}


class UserPublic(UserBase):
    id: int


class RefreshToken(SQLModel, table=True):
    __tablename__ = 'refresh_token'

    id: int | None = Field(default=None, primary_key=True)
    user_id: int | None = Field(default=None, foreign_key="user.id")
    token_hash: str = Field(index=True, unique=True)
    expires_at: datetime
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))
    revoked: bool = False


class PasswordResetToken(SQLModel, table=True):
    __tablename__ = 'password_reset_token'

    id: int | None = Field(default=None, primary_key=True)
    token_hash: str = Field(index=True, unique=True)
    user_id: int = Field(foreign_key="user.id")
    expires_at: datetime
    used_at: datetime | None = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))
