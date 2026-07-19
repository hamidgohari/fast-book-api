from sqlmodel import SQLModel, Field

from app.models.auth import UserPublic


class UserProfileBase(SQLModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = Field(default=None, max_length=11)
    avatar: str | None = None


class UserProfile(UserProfileBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(unique=True, index=True, foreign_key="user.id")


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileUpdate(SQLModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = Field(default=None, max_length=11)
    avatar: str | None = None


class UserProfileRead(UserProfileBase):
    id: int
    user: UserPublic


class UserProfilePublic(UserProfileBase):
    id: int


