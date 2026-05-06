from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, EmailStr, Field


class Role(str, Enum):
    ADMIN = "admin"
    ML_ENGINEER = "ml_engineer"
    ANALYST = "analyst"
    READ_ONLY = "read_only"


ROLE_PERMISSIONS: dict[Role, set[str]] = {
    Role.ADMIN: {"models:infer", "models:deploy", "logs:read", "gpu:access"},
    Role.ML_ENGINEER: {"models:infer", "models:deploy", "gpu:access"},
    Role.ANALYST: {"models:infer", "logs:read"},
    Role.READ_ONLY: {"logs:read"},
}

MODEL_ALLOWLIST: dict[Role, set[str]] = {
    Role.ADMIN: {"llama", "deepseek", "mistral", "embeddings"},
    Role.ML_ENGINEER: {"llama", "deepseek", "mistral", "embeddings"},
    Role.ANALYST: {"llama", "mistral", "embeddings"},
    Role.READ_ONLY: set(),
}


class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    username: str
    email: EmailStr
    hashed_password: str
    role: Role = Role.READ_ONLY
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class InferenceRequest(BaseModel):
    model_name: str = Field(..., examples=["llama"])
    prompt: str = Field(..., min_length=1)
    max_tokens: int = Field(default=256, ge=1, le=4096)
    metadata: dict[str, str] = Field(default_factory=dict)


class InferenceResponse(BaseModel):
    request_id: str
    model_name: str
    output: str
    latency_ms: float
    token_count: int
    backend: str


class AuditEvent(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    username: str
    event_type: str
    model_name: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    latency_ms: float | None = None
    token_count: int | None = None
    status: str
    metadata: dict[str, str] = Field(default_factory=dict)
