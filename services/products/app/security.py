import os

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

_bearer_scheme = HTTPBearer(auto_error=False)


def require_jwt(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> dict:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    try:
        payload = jwt.decode(
            credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM],
            options={"require_exp": True},
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    return payload


def can_view_hidden(credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme)) -> bool:
    return bool(credentials and require_jwt(credentials).get("role") == "admin")


def require_admin(payload: dict = Depends(require_jwt)):
    if payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


def require_service(payload: dict = Depends(require_jwt)):
    if payload.get("role") != "service":
        raise HTTPException(status_code=403, detail="Service access required")
