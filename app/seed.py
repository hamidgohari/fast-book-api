from sqlmodel import Session, select

from app.core.database import engine
from app.permissions import PERMISSIONS
from app.roles import ROLES
from app.dependencies import SessionDep
from app.models import (
    Permission,
    Role,
    User,
)


def seed_permissions(session: SessionDep):
    existing = {
        p.name: p
        for p in session.exec(select(Permission)).all()
    }

    for permission_name in PERMISSIONS:
        if permission_name in existing:
            continue

        session.add(
            Permission(
                name=permission_name,
            )
        )

    session.commit()


def seed_roles(session: SessionDep):
    existing = {
        r.name: r
        for r in session.exec(select(Role)).all()
    }

    for role_name in ROLES:
        if role_name in existing:
            continue

        session.add(
            Role(
                name=role_name,
            )
        )

    session.commit()


def assign_permissions(session: SessionDep):
    permissions = {
        p.name: p
        for p in session.exec(select(Permission)).all()
    }

    roles = {
        r.name: r
        for r in session.exec(select(Role)).all()
    }

    for role_name, permission_names in ROLES.items():
        role = roles[role_name]

        current_permissions = {
            p.name for p in role.permissions
        }

        for permission_name in permission_names:
            if permission_name in current_permissions:
                continue

            role.permissions.append(
                permissions[permission_name]
            )

    session.commit()


def assign_role(
    session: SessionDep,
    user: User,
    role_name: str,
):
    role = session.exec(
        select(Role).where(
            Role.name == role_name
        )
    ).one()

    if role not in user.roles:
        user.roles.append(role)
        session.commit()


def assign_role_by_email(
    session: SessionDep,
    email: str,
    role_name: str,
):
    user = session.exec(
        select(User).where(
            User.email == email
        )
    ).first()

    if user is None:
        return

    assign_role(
        session=session,
        user=user,
        role_name=role_name,
    )


def seed():
    with Session(engine) as session:
        seed_permissions(session)
        seed_roles(session)
        assign_permissions(session)


if __name__ == "__main__":
    seed()
