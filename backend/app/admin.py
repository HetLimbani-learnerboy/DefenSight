"""Controlled local user provisioning: python -m app.admin --email ... --role ..."""
import argparse
from sqlalchemy import select

from app.core.config import settings
from app.db.models import AuditEvent, Role, User, UserRole
from app.db.session import get_session_factory


def main():
    parser = argparse.ArgumentParser(description="Provision a DefenSight Cognito identity and database roles.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--cognito-sub", required=True)
    parser.add_argument("--role", action="append", choices=["ADMINISTRATOR", "INCIDENT_OFFICER", "LOGISTICS_OFFICER", "MAINTENANCE_OFFICER"], required=True)
    args = parser.parse_args()
    if settings.environment.lower() not in {"local", "development"}:
        parser.error("This helper is limited to local/development. Use your controlled production provisioning process.")
    with get_session_factory().begin() as db:
        user = db.scalar(select(User).where(User.cognito_sub == args.cognito_sub))
        if user is None:
            user = db.scalar(select(User).where(User.email == args.email.lower()))
        if user is None:
            user = User(cognito_sub=args.cognito_sub, email=args.email.lower(), full_name=args.name, is_active=True)
            db.add(user); db.flush()
        else:
            user.cognito_sub = args.cognito_sub
            user.email = args.email.lower()
            user.full_name = args.name
            user.is_active = True
        for role_name in sorted(set(args.role)):
            role = db.scalar(select(Role).where(Role.role_name == role_name))
            if role is None:
                role = Role(role_name=role_name, description="DefenSight access role")
                db.add(role); db.flush()
            if not db.get(UserRole, (user.id, role.id)):
                db.add(UserRole(user_id=user.id, role_id=role.id))
        db.add(AuditEvent(action="user.provisioned", entity_type="user", entity_id=str(user.id),
                          after_data={"email": user.email, "roles": sorted(set(args.role))}))
    print(f"Provisioned {args.email.lower()} with roles: {', '.join(sorted(set(args.role)))}")


if __name__ == "__main__":
    main()
