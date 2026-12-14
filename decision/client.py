"""pokerai HTTP 客户端：鉴权、超时、错误分类、配额回执。

错误分类（见 pokerai 文档「错误」）：
- 400 / 422 输入不合法          → API_400
- 401 / 403 缺少或无效的 Key    → API_AUTH
- 404 / 409 / 410 没有数据、缓存已变化、token 过期 → CACHE_MISS
- 402、429 *quota_exceeded      → API_QUOTA
- 429 其他（求解器忙）/ 5xx     → API_BUSY
- 超时                          → API_TIMEOUT

只有 retry=True 的请求（免费接口）在 429 busy / 502 时重试。扣费接口不重试。
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional

import requests

from decision.fallback import FallbackReason

logger = logging.getLogger(__name__)

QUOTA_ERRORS = ("quota_exceeded", "solve_quota_exceeded", "cache_quota_exceeded")
RETRY_DELAYS_S = (1.0, 2.0)


class ApiError(Exception):
    def __init__(self, reason: FallbackReason, status: Optional[int] = None, detail: str = "") -> None:
        super().__init__(f"{reason.value} status={status} {detail}".strip())
        self.reason = reason
        self.status = status
        self.detail = detail


def classify(status: int, body: Dict[str, Any]) -> FallbackReason:
    error = str(body.get("error") or "")
    if status in (400, 422):
        return FallbackReason.API_400
    if status in (401, 403):
        return FallbackReason.API_AUTH
    if status in (404, 409, 410):
        return FallbackReason.CACHE_MISS
    if status == 402:
        return FallbackReason.API_QUOTA
    if status == 429:
        return FallbackReason.API_QUOTA if error in QUOTA_ERRORS else FallbackReason.API_BUSY
    if status >= 500:
        return FallbackReason.API_BUSY
    return FallbackReason.API_ERROR


class PokeraiClient:
    def __init__(self, api_key: str, base_url: str = "https://pokerai.bet",
                 session: Optional[requests.Session] = None) -> None:
        self._api_key = api_key or ""
        self._base_url = base_url.rstrip("/")
        self._session = session or requests.Session()
        self.last_quota: Optional[Dict[str, Any]] = None

    @property
    def has_key(self) -> bool:
        return bool(self._api_key)

    def post(self, path: str, body: Dict[str, Any], timeout_s: float, retry: bool = False) -> Dict[str, Any]:
        """发 POST 请求，返回 JSON。失败抛 ApiError。timeout_s 是包括重试在内的总时间。"""
        return self._request("POST", path, timeout_s, retry, json=body)

    def get(self, path: str, params: Dict[str, Any], timeout_s: float, retry: bool = True) -> Dict[str, Any]:
        return self._request("GET", path, timeout_s, retry, params=params)

    def _request(self, method: str, path: str, timeout_s: float, retry: bool, **kwargs: Any) -> Dict[str, Any]:
        if not self._api_key:
            raise ApiError(FallbackReason.NO_API_KEY)
        url = self._base_url + path
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}
        deadline = time.monotonic() + timeout_s
        attempt = 0
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ApiError(FallbackReason.API_TIMEOUT, detail=f"{timeout_s}s")
            start = time.monotonic()
            try:
                resp = self._session.request(method, url, headers=headers, timeout=remaining, **kwargs)
            except requests.exceptions.Timeout:
                raise ApiError(FallbackReason.API_TIMEOUT, detail=f"{timeout_s}s")
            except requests.exceptions.RequestException as e:
                raise ApiError(FallbackReason.API_ERROR, detail=type(e).__name__)
            elapsed_ms = (time.monotonic() - start) * 1000

            try:
                data = resp.json()
            except ValueError:
                data = {}
            if not isinstance(data, dict):
                data = {}

            if resp.status_code == 200:
                self._log_quota(path, data, elapsed_ms)
                return data

            reason = classify(resp.status_code, data)
            detail = f"{data.get('error', '')} {data.get('message', '')}".strip()
            logger.warning(f"[pokerai] {path} {resp.status_code} {detail} ({elapsed_ms:.0f}ms)")
            retryable = reason == FallbackReason.API_BUSY and resp.status_code in (429, 502)
            if retry and retryable and attempt < len(RETRY_DELAYS_S):
                delay = RETRY_DELAYS_S[attempt]
                attempt += 1
                if time.monotonic() + delay < deadline:
                    time.sleep(delay)
                    continue
            raise ApiError(reason, resp.status_code, detail)

    def _log_quota(self, path: str, data: Dict[str, Any], elapsed_ms: float) -> None:
        quota = data.get("quota") or data.get("cache_quota")
        if isinstance(quota, dict):
            self.last_quota = quota
            kind = "配额" if "quota" in data else "cache 配额"
            logger.info(f"[pokerai] {path} 200 ({elapsed_ms:.0f}ms) {kind} {quota.get('used')}/{quota.get('limit')}")
        else:
            logger.info(f"[pokerai] {path} 200 ({elapsed_ms:.0f}ms)")
