import pytest
import requests

import decision.client as client_module
from decision.client import ApiError, PokeraiClient
from decision.fallback import FallbackReason

KEY = "gto_test_key"


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body

    def json(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


class FakeSession:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, headers, timeout, json=None, params=None):
        self.calls.append({"method": method, "url": url, "json": json, "params": params,
                           "headers": headers, "timeout": timeout})
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(client_module.time, "sleep", lambda s: None)


def make(*responses, key=KEY):
    session = FakeSession(*responses)
    return PokeraiClient(key, "https://example.test/", session=session), session


def test_ok_sends_bearer_and_records_quota():
    c, s = make(FakeResponse(200, {"strategy": [], "quota": {"used": 7, "limit": 100}}))
    data = c.post("/v1/gto/preflop", {"a": 1}, timeout_s=4)
    assert data["strategy"] == []
    assert c.last_quota == {"used": 7, "limit": 100}
    call = s.calls[0]
    assert call["url"] == "https://example.test/v1/gto/preflop"
    assert call["headers"]["Authorization"] == f"Bearer {KEY}"
    assert 0 < call["timeout"] <= 4


def test_no_key_does_not_send():
    c, s = make(key="")
    with pytest.raises(ApiError) as e:
        c.post("/v1/gto/preflop", {}, timeout_s=4)
    assert e.value.reason == FallbackReason.NO_API_KEY
    assert s.calls == []


@pytest.mark.parametrize("status,body,reason", [
    (400, {"error": "invalid_actions"}, FallbackReason.API_400),
    (401, {"error": "missing_api_key"}, FallbackReason.API_AUTH),
    (404, {"error": "no_solution"}, FallbackReason.CACHE_MISS),
    (410, {"error": "cache_token_expired"}, FallbackReason.CACHE_MISS),
    (402, {"error": "cache_quota_exceeded"}, FallbackReason.API_QUOTA),
    (429, {"error": "cache_quota_exceeded"}, FallbackReason.API_QUOTA),
    (429, {"error": "quota_exceeded"}, FallbackReason.API_QUOTA),
    (429, {"error": "busy"}, FallbackReason.API_BUSY),
    (502, ValueError("not json"), FallbackReason.API_BUSY),
])
def test_errors_are_classified(status, body, reason):
    c, _ = make(FakeResponse(status, body))
    with pytest.raises(ApiError) as e:
        c.post("/x", {}, timeout_s=4)
    assert e.value.reason == reason
    assert e.value.status == status


def test_timeout_and_network_error():
    c, _ = make(requests.exceptions.ReadTimeout())
    with pytest.raises(ApiError) as e:
        c.post("/x", {}, timeout_s=4)
    assert e.value.reason == FallbackReason.API_TIMEOUT
    c, _ = make(requests.exceptions.ConnectionError())
    with pytest.raises(ApiError) as e:
        c.post("/x", {}, timeout_s=4)
    assert e.value.reason == FallbackReason.API_ERROR


def test_paid_request_is_not_retried():
    c, s = make(FakeResponse(502, {}), FakeResponse(200, {}))
    with pytest.raises(ApiError):
        c.post("/x", {}, timeout_s=4)
    assert len(s.calls) == 1


def test_free_request_retries_busy():
    c, s = make(FakeResponse(429, {"error": "busy"}), FakeResponse(502, {}), FakeResponse(200, {"ok": 1}))
    assert c.post("/x", {}, timeout_s=10, retry=True) == {"ok": 1}
    assert len(s.calls) == 3


def test_retry_stops_at_deadline():
    c, s = make(FakeResponse(502, {}), FakeResponse(200, {}))
    with pytest.raises(ApiError) as e:
        c.post("/x", {}, timeout_s=0.5, retry=True)  # 第一次退避 1s 超过总时间
    assert e.value.reason == FallbackReason.API_BUSY
    assert len(s.calls) == 1


def test_get_sends_params_and_records_cache_quota():
    c, s = make(FakeResponse(200, {"items": []}), FakeResponse(200, {"cache_quota": {"used": 1, "limit": 2000}}))
    assert c.get("/v1/gto/postflop/cache/coverage", {"board": "2c2d2h"}, timeout_s=4) == {"items": []}
    assert s.calls[0]["method"] == "GET" and s.calls[0]["params"] == {"board": "2c2d2h"}
    c.post("/v1/gto/postflop/cache/query", {}, timeout_s=4)
    assert c.last_quota == {"used": 1, "limit": 2000}
