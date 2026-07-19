from app.dependencies import SessionDep
from app.models.auth import User
from app.models.profile import UserProfile


def create_profile(user: User, session: SessionDep) -> UserProfile:
    profile = UserProfile(
        user_id=user.id
    )
    session.add(profile)
    session.commit()
    session.refresh(profile)

    return profile
