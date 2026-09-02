# Auth service

Simple auth service that issues JWT for admin access.

## Environment

```
JWT_SECRET=dev-secret
JWT_ALGORITHM=HS256
TOKEN_EXPIRE_SECONDS=3600
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=$pbkdf2-sha256$29000$BgCAcG5NSYkR4tx7j7GWMg$7gw5pplG.NN8hAmi5OPZXoFNRwPoy0Gk0Dg6.Ca5pkE
```

Generate a new hash:

```
python -c "from passlib.context import CryptContext; print(CryptContext(schemes=['pbkdf2_sha256']).hash('your-password'))"
```

## Run

```
uvicorn app.main:app --reload --port 8000
```

## Endpoints

- POST /auth/login
- GET /health
