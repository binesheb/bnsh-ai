"""Simple public BNSHRuntime facade."""
from __future__ import annotations

from ..backends.base import Backend
from ..messages import Message
from ..model import ModelInfo
from .base import ChatMessage, GenerationConfig
from .manager import RuntimeManager
from .mock import MockARIVProvider


class _LegacyBackendProvider:
    """Adapt the original SDK backend contract to the runtime manager."""

    def __init__(self, backend: Backend):
        self.backend = backend
        self.name = type(backend).__name__

    def generate(self, messages: list[ChatMessage], config: GenerationConfig) -> str:
        if len(messages) == 1 and messages[0].role == "user":
            return self.backend.chat(messages[0].content)
        return self.backend.chat_messages(
            [Message(role=message.role, content=message.content) for message in messages]
        )

    def stream(self, messages: list[ChatMessage], config: GenerationConfig):
        yield self.generate(messages, config)


class BNSHRuntime:
    def __init__(self, model: str | None = None, backend: str | Backend = "auto"):
        self.model = model
        self.backend = backend
        self.manager = RuntimeManager()
        self._legacy_backend = backend if isinstance(backend, Backend) else None
        if self._legacy_backend is not None:
            self.manager.load(model or "development", _LegacyBackendProvider(self._legacy_backend))
        elif backend == "mock" or (backend == "auto" and model == "development"):
            self.manager.load(model or "development", MockARIVProvider())

    def chat(self, message: str) -> str:
        if not message.strip():
            raise ValueError("message must not be empty")
        return self.manager.generate(
            [ChatMessage(role="user", content=message)],
            GenerationConfig(),
        )

    def model_info(self) -> ModelInfo | None:
        """Return metadata supplied by an explicit SDK backend, if available."""
        if self._legacy_backend is not None:
            return self._legacy_backend.info()
        return None
