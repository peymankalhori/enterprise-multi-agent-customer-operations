import secrets

from fastapi import Header, HTTPException, status

from app.core.config import settings


async def require_operator(
    x_operator_token: str | None = Header(default=None),
) -> str:
    configured_token = (
        settings.operator_api_token.get_secret_value()
    )

    if not configured_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Operator authentication is not configured.",
        )

    if not x_operator_token or not secrets.compare_digest(
        x_operator_token,
        configured_token,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid operator credentials.",
        )

    return settings.operator_id