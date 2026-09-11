import os
import time

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
SERVICE_TOKEN_SUBJECT = os.getenv("SERVICE_TOKEN_SUBJECT", "orders-service")
SERVICE_TOKEN_TTL_SECONDS = int(os.getenv("SERVICE_TOKEN_TTL_SECONDS", "3600"))

_bearer_scheme = HTTPBearer(auto_error=False)
_cached_token: str | None = None
_cached_exp: int = 0


def require_admin(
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

    if payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return payload


def get_service_token() -> str:
    global _cached_token, _cached_exp
    now = int(time.time())

    if _cached_token and now < (_cached_exp - 60):
        return _cached_token

    exp = now + SERVICE_TOKEN_TTL_SECONDS
    token_payload = {
        "sub": SERVICE_TOKEN_SUBJECT,
        "role": "service",
        "iat": now,
        "exp": exp,
    }

    token = jwt.encode(token_payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    _cached_token = token
    _cached_exp = exp
    return token
