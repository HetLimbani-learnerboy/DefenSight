"""Cognito JWT verification and database-backed role checks."""
from functools import lru_cache
import jwt
from fastapi import Depends, Header, HTTPException
from jwt import PyJWKClient
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.db.dependencies import get_db
from app.db.models import User, UserRole


@lru_cache(maxsize=1)
def _jwk_client():
    pool = settings.cognito_user_pool_id
    region = settings.cognito_region
    if not pool or not region:
        raise HTTPException(503, "Cognito authentication is not configured.")
    return PyJWKClient(f"https://cognito-idp.{region}.amazonaws.com/{pool}/.well-known/jwks.json")


def _auth_db():
    if settings.storage_mode == "memory" and settings.environment.lower() in {"local", "development", "test"}:
        yield None
        return
    yield from get_db()


def get_current_user(
    authorization: str | None = Header(default=None),
    x_dev_user_email: str | None = Header(default=None),
    db: Session | None = Depends(_auth_db),
) -> User | None:
    if settings.storage_mode == "memory" and settings.environment.lower() in {"local", "development", "test"}:
        if settings.auth_required:
            raise HTTPException(503, "Authentication requires PostgreSQL user records; memory mode is not an authenticated store.")
        return None
    if settings.environment.lower() in {"local", "development", "test"} and settings.local_auth_enabled and x_dev_user_email:
        user = db.scalar(select(User).options(selectinload(User.role_links).selectinload(UserRole.role)).where(User.email == x_dev_user_email))
        if user and user.is_active:
            return user
        raise HTTPException(401, "Development user is unknown or inactive.")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Bearer authentication is required.", headers={"WWW-Authenticate": "Bearer"})
    token = authorization.split(" ", 1)[1]
    try:
        unverified_claims = jwt.decode(token, options={"verify_signature": False, "verify_exp": False})
        token_use = unverified_claims.get("token_use")
        signing_key = _jwk_client().get_signing_key_from_jwt(token).key
        issuer = settings.jwt_issuer or f"https://cognito-idp.{settings.cognito_region}.amazonaws.com/{settings.cognito_user_pool_id}"
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            options={"require": ["exp", "sub", "iss"], "verify_aud": False},
            issuer=issuer,
        )
        if claims.get("token_use") not in {"id", "access"}:
            raise ValueError("Unsupported Cognito token type")
        expected_client = settings.jwt_audience or settings.cognito_app_client_id
        if claims.get("token_use") == "id" and claims.get("aud") != expected_client:
            raise ValueError("Cognito ID token is for a different app client")
        if claims.get("token_use") == "access" and claims.get("client_id") != expected_client:
            raise ValueError("Cognito access token is for a different app client")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(401, "Invalid or expired Cognito token.", headers={"WWW-Authenticate": "Bearer"}) from exc
    user = db.scalar(select(User).options(selectinload(User.role_links).selectinload(UserRole.role)).where(User.cognito_sub == claims["sub"]))
    if not user or not user.is_active:
        raise HTTPException(403, "Authenticated identity is not linked to an active DefenSight user.")
    return user


def require_roles(*allowed_roles: str):
    allowed = {role.upper() for role in allowed_roles}

    def dependency(user: User | None = Depends(get_current_user)) -> User | None:
        if user is None and not settings.auth_required and settings.storage_mode == "memory" and settings.environment.lower() in {"local", "development", "test"}:
            return None
        actual = {link.role.role_name.upper() for link in user.role_links}
        if not actual.intersection(allowed):
            raise HTTPException(403, "This operation is not allowed for the assigned role.")
        return user

    return dependency
