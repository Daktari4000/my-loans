from functools import lru_cache

import jwt
from fastapi import HTTPException
from jwt import PyJWKClient

from app.config import get_settings


@lru_cache
def jwks_client():
    settings = get_settings()
    if not settings.supabase_url:
        raise RuntimeError("SUPABASE_URL is required")
    return PyJWKClient(
        f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json",
        cache_jwk_set=True,
        lifespan=300,
        timeout=5,
    )


def verify_access_token(token: str) -> dict:
    settings = get_settings()
    issuer = getattr(settings, "resolved_supabase_jwt_issuer", settings.supabase_jwt_issuer)
    try:
        if not isinstance(token, str) or not token.strip():
            raise jwt.InvalidTokenError("Missing token")
        if not issuer:
            raise RuntimeError("SUPABASE_JWT_ISSUER or SUPABASE_URL is required")
        key = jwks_client().get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            key.key,
            algorithms=["ES256", "RS256"],
            audience=settings.supabase_jwt_audience,
            issuer=issuer,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
            leeway=30,
        )
        if not isinstance(claims.get("sub"), str) or not claims["sub"]:
            raise jwt.InvalidTokenError("Missing subject")
        return claims
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Authentication required") from exc
