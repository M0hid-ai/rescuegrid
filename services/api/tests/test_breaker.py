"""Circuit breaker: global failures open it, request-specific rejections do not."""

from app.llm import client


class _ApiError(Exception):
    def __init__(self, code):
        super().__init__(f"code {code}")
        self.code = code


def _reset():
    client.record_success()


def test_auth_failure_opens_breaker():
    _reset()
    client.record_failure(_ApiError(401))
    assert client._state["open_until"] > 0
    _reset()


def test_bad_request_does_not_open_breaker():
    _reset()
    client.record_failure(_ApiError(400))
    assert client._state["open_until"] == 0.0
    assert "400" in client._state["last_error"]
    _reset()


def test_unknown_model_opens_breaker():
    _reset()
    client.record_failure(_ApiError(404))
    assert client._state["open_until"] > 0
    _reset()


def test_network_error_opens_breaker():
    _reset()
    client.record_failure(ConnectionError("down"))
    assert client._state["open_until"] > 0
    _reset()
