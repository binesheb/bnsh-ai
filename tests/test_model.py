from bnsh import BNSHRuntime, ModelInfo
from bnsh.backends import EchoBackend


class InfoBackend(EchoBackend):
    def info(self):
        return ModelInfo(id="development", architecture="echo", languages=("en",))


def test_model_info():
    runtime = BNSHRuntime(backend=InfoBackend())
    assert runtime.model_info().id == "development"
    assert runtime.chat("Hello") == "Hello"


def test_model_info_is_optional():
    assert BNSHRuntime(backend=EchoBackend()).model_info() is None
    assert BNSHRuntime(model="development").model_info() is None
    assert BNSHRuntime().model_info() is None
