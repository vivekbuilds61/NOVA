import secrets
from fastapi import Header, HTTPException
from nova.config import get_settings

async def verify_api_key(x_nova_api_key: str | None = Header(default=None)):
    settings = get_settings()
    if not settings.api_key:
        if settings.env.lower() == "production": raise HTTPException(status_code=503, detail="API authentication is not configured")
        return True
    if x_nova_api_key is None or not secrets.compare_digest(x_nova_api_key, settings.api_key):
        raise HTTPException(status_code=401, detail="Invalid or missing NOVA API key")
    return True
