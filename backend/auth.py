from fastapi import APIRouter, Depends, HTTPException
from fastapi_users import FastAPIUsers
from fastapi_users.authentication import JWTAuthentication
from fastapi_users.db import SQLAlchemyUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from config import settings
from database import get_db, SessionLocal
from models import User

# Auth setup
def get_user_db(session: Session = Depends(get_db)):
    yield SQLAlchemyUserDatabase(session, User)

jwt_authentication = JWTAuthentication(
    secret=settings.secret_key,
    lifetime_seconds=3600,
    tokenUrl="/auth/jwt/login",
)

fastapi_users = FastAPIUsers(
    get_user_db,
    [jwt_authentication],
    User,
    User,
    User,
)

auth_router = APIRouter()
auth_router.include_router(
    fastapi_users.get_auth_router(jwt_authentication),
    prefix="/auth/jwt",
    tags=["auth"],
)
auth_router.include_router(
    fastapi_users.get_register_router(User, User),
    prefix="/auth",
    tags=["auth"],
)
auth_router.include_router(
    fastapi_users.get_users_router(User, User),
    prefix="/users",
    tags=["users"],
)

current_active_user = fastapi_users.current_user(active=True)</content>
<parameter name="filePath">/Users/lukasz/ai-saas-builder/backend/auth.py