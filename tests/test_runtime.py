import pytest

from bnsh import BNSHRuntime
from bnsh.backends import EchoBackend


def test_runtime_requires_backend():
    runtime = BNSHRuntime(model="unconfigured")
    with pytest.raises(RuntimeError):
        runtime.chat("Hello")


def test_explicit_sdk_backend_is_used_for_development():
    runtime = BNSHRuntime(model="development", backend=EchoBackend())
    assert runtime.manager.ready
    assert runtime.chat("Hello") == "Hello"


def test_mock_runtime_is_explicit_or_development_only():
    assert "Hello" in BNSHRuntime(backend="mock").chat("Hello")
    assert "Hello" in BNSHRuntime(model="development").chat("Hello")
    with pytest.raises(RuntimeError):
        BNSHRuntime(model="development", backend="unsupported").chat("Hello")


def test_blank_prompt_is_rejected():
    with pytest.raises(ValueError):
        BNSHRuntime(backend="mock").chat("  ")
