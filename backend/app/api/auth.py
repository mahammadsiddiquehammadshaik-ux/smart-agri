"""Authentication utilities and user-level isolation dependencies."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.db import get_db
from app.models import Farm, User

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)
ALGORITHM = "HS256"


def create_access_token(user_id: str, expires_hours: int = 24) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=expires_hours)
    return jwt.encode({"sub": user_id, "exp": expire}, settings.secret_key, algorithm=ALGORITHM)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve authenticated user from Bearer JWT; supports demo fallback in dev mode."""
    if credentials and credentials.credentials:
        try:
            payload = jwt.decode(credentials.credentials, settings.secret_key, algorithms=[ALGORITHM])
            user_id = payload.get("sub")
            if user_id:
                user = db.query(User).filter(User.id == user_id).first()
                if user:
                    return user
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    # In development mode, allow seamless demo farmer access when no token is passed
    if settings.app_env == "development":
        demo_user = db.query(User).filter(User.email == "farmer@smartagri.ai").first()
        if demo_user:
            return demo_user

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")


def get_user_farm(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Farm:
    """Return the farm owned by the authenticated user (enforcing user-level isolation)."""
    farm = db.query(Farm).filter(Farm.user_id == user.id).first()
    if not farm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No farm found for user")
    return farm
