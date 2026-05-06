from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core.config import Settings, get_settings
from app.core.security import create_token, decode_token
from app.models import AuditEvent, InferenceRequest, InferenceResponse, LoginRequest, TokenPair, User
from app.services.audit import AuditLog
from app.services.inference import InferenceGateway
from app.services.rate_limiter import InMemoryRateLimiter
from app.services.rbac import require_model_access, require_permission
from app.services.users import UserStore

settings = get_settings()
user_store = UserStore()
audit_log = AuditLog()
rate_limiter = InMemoryRateLimiter(settings.request_limit, settings.request_window_seconds)
inference_gateway = InferenceGateway(settings)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

app = FastAPI(
    title=settings.app_name,
    description="Authenticated and authorized gateway for GPU-accelerated AI inference on NVIDIA infrastructure.",
    version="0.1.0",
)


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    try:
        payload = decode_token(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("typ") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Access token required")

    user = user_store.get_by_id(str(payload.get("sub")))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.post("/auth/login", response_model=TokenPair)
def login(credentials: LoginRequest) -> TokenPair:
    user = user_store.authenticate(credentials.username, credentials.password)
    if not user:
        audit_log.record(
            AuditEvent(
                user_id="unknown",
                username=credentials.username,
                event_type="auth.login",
                status="failed",
            )
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    claims = {"role": user.role, "username": user.username}
    access_token = create_token(user.id, "access", settings.access_token_minutes, claims)
    refresh_token = create_token(user.id, "refresh", settings.refresh_token_minutes, claims)
    audit_log.record(
        AuditEvent(user_id=user.id, username=user.username, event_type="auth.login", status="success")
    )
    return TokenPair(access_token=access_token, refresh_token=refresh_token)


@app.post("/auth/refresh", response_model=TokenPair)
def refresh(refresh_token: str) -> TokenPair:
    try:
        payload = decode_token(refresh_token)
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc

    if payload.get("typ") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token required")

    user = user_store.get_by_id(str(payload.get("sub")))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    claims = {"role": user.role, "username": user.username}
    return TokenPair(
        access_token=create_token(user.id, "access", settings.access_token_minutes, claims),
        refresh_token=create_token(user.id, "refresh", settings.refresh_token_minutes, claims),
    )


@app.post("/v1/inference", response_model=InferenceResponse)
async def infer(payload: InferenceRequest, user: Annotated[User, Depends(get_current_user)]) -> InferenceResponse:
    require_model_access(user, payload.model_name)
    rate_limiter.check(user.id)
    response = await inference_gateway.infer(payload)
    audit_log.record(
        AuditEvent(
            request_id=response.request_id,
            user_id=user.id,
            username=user.username,
            event_type="model.inference",
            model_name=payload.model_name,
            latency_ms=response.latency_ms,
            token_count=response.token_count,
            status="success",
            metadata=payload.metadata,
        )
    )
    return response


@app.get("/admin/audit", response_model=list[AuditEvent])
def read_audit_log(user: Annotated[User, Depends(get_current_user)]) -> list[AuditEvent]:
    require_permission(user, "logs:read")
    return audit_log.list_events()


@app.get("/admin/metrics")
def metrics(user: Annotated[User, Depends(get_current_user)]) -> dict[str, int | str]:
    require_permission(user, "logs:read")
    return {
        "active_users": 3,
        "audit_events": len(audit_log.list_events()),
        "gpu_backend": "nvidia-triton-or-nim" if settings.inference_backend_url else "mock",
    }
