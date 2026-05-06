from time import perf_counter
from uuid import uuid4

import httpx

from app.core.config import Settings
from app.models import InferenceRequest, InferenceResponse


class InferenceGateway:
    """Forwards inference requests to NVIDIA Triton/NIM or a local mock backend."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def infer(self, payload: InferenceRequest) -> InferenceResponse:
        started = perf_counter()
        request_id = str(uuid4())
        if self.settings.inference_backend_url:
            response = await self._forward(payload)
            backend = str(self.settings.inference_backend_url)
            output = response.get("output") or response.get("text") or str(response)
            token_count = int(response.get("token_count", len(output.split())))
        elif self.settings.allow_mock_inference:
            backend = "mock-nvidia-backend"
            output = f"[{payload.model_name}] secure mock response: {payload.prompt[:120]}"
            token_count = len(payload.prompt.split()) + min(payload.max_tokens, 16)
        else:
            raise RuntimeError("No inference backend configured")

        latency_ms = (perf_counter() - started) * 1000
        return InferenceResponse(
            request_id=request_id,
            model_name=payload.model_name,
            output=output,
            latency_ms=round(latency_ms, 3),
            token_count=token_count,
            backend=backend,
        )

    async def _forward(self, payload: InferenceRequest) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(str(self.settings.inference_backend_url), json=payload.model_dump())
            response.raise_for_status()
            return response.json()
