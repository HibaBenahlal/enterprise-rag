"""Seed demo roles/users (fictional, local only) — idempotent."""
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.models import Role, User

DEMO_ROLES = ["Admin", "Employee", "HR Manager", "Finance Manager"]

DEMO_USERS = [
    ("admin@atlas.ma", "Admin", "Admin Atlas", "Admin123!"),
    ("employee@atlas.ma", "Employee", "Sara Bennani (Employée)", "Employee123!"),
    ("hr@atlas.ma", "HR Manager", "Yasmine El Amrani (RH)", "HrManager123!"),
    ("finance@atlas.ma", "Finance Manager", "Omar Haddad (Finance)", "Finance123!"),
]


def seed_users(db: Session) -> dict:
    roles = {}
    for name in DEMO_ROLES:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=f"Rôle démo {name}")
            db.add(role)
            db.commit()
            db.refresh(role)
        roles[name] = role
    created = []
    for email, role_name, full_name, password in DEMO_USERS:
        if db.query(User).filter(User.email == email).first():
            continue
        db.add(User(
            email=email, full_name=full_name,
            hashed_password=hash_password(password), role_id=roles[role_name].id,
        ))
        created.append(email)
    db.commit()
    return {"roles": list(roles.keys()), "created_users": created}
