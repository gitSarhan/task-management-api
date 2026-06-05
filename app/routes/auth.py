"""Authentication routes: register and login."""
from fastapi import APIRouter, HTTPException, Request, status
from pymongo.errors import DuplicateKeyError

from app.config import settings
from app.core.rate_limit import limiter
from app.core.security import create_access_token, verify_password
from app.crud import users as users_crud
from app.db import get_db
from app.models.user import Token, UserCreate, UserLogin, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
@limiter.limit(settings.rate_limit_auth)
async def register(request: Request, payload: UserCreate) -> UserOut:
    db = get_db()
    try:
        user = await users_crud.create(db, payload)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists",
        )
    return UserOut(**user)


@router.post("/login", response_model=Token, summary="Log in and receive a JWT")
@limiter.limit(settings.rate_limit_auth)
async def login(request: Request, payload: UserLogin) -> Token:
    db = get_db()
    user = await users_crud.get_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(subject=str(user["_id"]))
    return Token(access_token=token)
