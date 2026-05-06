from fastapi import HTTPException, status

from app.models import MODEL_ALLOWLIST, ROLE_PERMISSIONS, User


def require_permission(user: User, permission: str) -> None:
    if permission not in ROLE_PERMISSIONS[user.role]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' lacks permission '{permission}'",
        )


def require_model_access(user: User, model_name: str) -> None:
    require_permission(user, "models:infer")
    if model_name not in MODEL_ALLOWLIST[user.role]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot access model '{model_name}'",
        )
