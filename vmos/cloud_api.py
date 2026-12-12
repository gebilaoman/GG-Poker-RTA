"""
VMOSCloud HTTP API 客户端

负责：
1. HMAC-SHA256 鉴权签名
2. 发起 HTTP 请求
3. 封装常用 API（如 restartApp）

使用示例：
    from vmos.cloud_api import VmosCloudApiClient

    client = VmosCloudApiClient(access_key="...", secret_key="...")
    result = client.restart_app(pkg_name="com.example.app", pad_codes=["<padCode>"])
    print(result)
"""

import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests

import logging

logger = logging.getLogger(__name__)

DEFAULT_API_HOST = "api.vmoscloud.com"
SERVICE = "armcloud-paas"  # 固定服务名

_CONTENT_TYPE = "application/json"


def _json_dumps(body: Any) -> str:
    """与签名计算使用同一种序列化方式，避免'签名算的是 A，实际发的是 B'"""
    return json.dumps(body, separators=(",", ":"), ensure_ascii=False)


# -------------------------- 核心签名函数 --------------------------
def _hmac_sha256(key: bytes, msg: bytes) -> bytes:
    """HMAC-SHA256，key 和 msg 均为 bytes，返回 bytes"""
    return hmac.new(key, msg, hashlib.sha256).digest()


def _generate_signature(
    method: str,
    path: str,
    headers: Dict[str, str],
    body_str: str,
    access_key: str,
    secret_key: str,
) -> str:
    """
    生成 VMOSCloud 接口所需的 HMAC-SHA256 签名。

    签名流程：
      1. 构建规范化请求 (Canonical Request)
      2. 构建待签名字符串 (StringToSign)
      3. 派生签名密钥: SK -> short_x_date -> service -> "request"
      4. 签名: HexEncode(HMAC-SHA256(SigningKey, StringToSign))
    """
    x_date = headers["x-date"]
    short_x_date = x_date[:8]

    body_sha256 = hashlib.sha256(body_str.encode("utf-8")).hexdigest()

    content_type = headers["Content-Type"]
    x_host = headers["x-host"]
    signed_headers = "content-type;host;x-content-sha256;x-date"

    canonical_request = (
        f"host:{x_host}\n"
        f"x-date:{x_date}\n"
        f"content-type:{content_type}\n"
        f"signedHeaders:{signed_headers}\n"
        f"x-content-sha256:{body_sha256}"
    )

    credential_scope = f"{short_x_date}/{SERVICE}/request"
    hashed_canonical = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
    string_to_sign = f"HMAC-SHA256\n{x_date}\n{credential_scope}\n{hashed_canonical}"

    k_date = _hmac_sha256(secret_key.encode("utf-8"), short_x_date.encode("utf-8"))
    k_service = _hmac_sha256(k_date, SERVICE.encode("utf-8"))
    k_signing = _hmac_sha256(k_service, b"request")

    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    auth_header = (
        f"HMAC-SHA256 Credential={access_key}, "
        f"SignedHeaders={signed_headers}, "
        f"Signature={signature}"
    )
    return auth_header


class VmosCloudApiClient:
    """
    VMOSCloud HTTP API 客户端。

    负责 HMAC-SHA256 鉴权签名 + 发起 HTTP 请求。
    与 util/vmos_client.py (SSH/ADB 客户端) 不同，本类走 HTTP API。
    """

    def __init__(
        self,
        api_host: Optional[str] = None,
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        timeout_s: int = 15,
    ) -> None:
        self.api_host = api_host or DEFAULT_API_HOST
        self.access_key = access_key or ""
        self.secret_key = secret_key or ""
        self.timeout_s = timeout_s

    def request(
        self,
        method: str,
        api_path: str,
        body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        max_retries: int = 3,
    ) -> Any:
        method = method.upper()
        url = f"https://{self.api_host}{api_path}"

        body_str = _json_dumps(body) if body is not None else ""

        x_date = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        x_content_sha256 = hashlib.sha256(body_str.encode("utf-8")).hexdigest()

        headers: Dict[str, str] = {
            "Content-Type": _CONTENT_TYPE,
            "x-host": self.api_host,
            "x-date": x_date,
            "x-content-sha256": x_content_sha256,
        }
        headers["authorization"] = _generate_signature(
            method, api_path, headers, body_str, self.access_key, self.secret_key
        )

        import time
        last_error = None

        for attempt in range(max_retries):
            try:
                resp = requests.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    data=body_str,
                    timeout=self.timeout_s,
                )
                try:
                    return resp.json()
                except Exception:
                    return {"_http_status": resp.status_code, "_text": resp.text}

            except requests.exceptions.Timeout as e:
                last_error = f"超时: {e}"
                logger.warning(f"[VmosCloudApi] 请求超时 ({self.timeout_s}s), 准备重试 ({attempt+1}/{max_retries}): {url}")
            except requests.exceptions.RequestException as e:
                last_error = f"异常: {e}"
                logger.warning(f"[VmosCloudApi] 请求发生网络异常, 准备重试 ({attempt+1}/{max_retries}): {url}")
            
            if attempt < max_retries - 1:
                time.sleep(2.0)
                
        logger.error(f"[VmosCloudApi] 经过 {max_retries} 次重试且全部抛错，放弃请求: {url} - {last_error}")
        return {"code": 500, "msg": f"接口彻底请求失败 (重试 {max_retries} 次): {last_error}"}

    # -------------------- 便捷 API --------------------

    def user_pad_list(
        self,
        pad_code: Optional[str] = None,
        equipment_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """
        获取当前账号下的云手机列表。

        对应 API: POST /vcpcloud/api/padApi/userPadList
        """
        body: Dict[str, Any] = {}
        if pad_code:
            body["padCode"] = pad_code
        if equipment_ids:
            body["equipmentIds"] = equipment_ids

        logger.info(
            f"[VmosCloudApi] userPadList -> padCode={pad_code}, equipmentIds={equipment_ids}"
        )
        result = self.request("POST", "/vcpcloud/api/padApi/userPadList", body=body)
        logger.debug(f"[VmosCloudApi] userPadList 响应: {json.dumps(result, ensure_ascii=False)}")
        return result

    def restart_app(self, pkg_name: str, pad_codes: List[str]) -> Dict[str, Any]:
        """
        重启云手机上的应用。

        对应 API: POST /vcpcloud/api/padApi/restartApp

        Args:
            pkg_name: 应用包名（如 GG 扑克的包名）
            pad_codes: 需要执行重启的云手机 padCode 列表

        Returns:
            API 响应 dict
        """
        body = {
            "pkgName": pkg_name,
            "padCodes": pad_codes,
        }
        logger.info(
            f"[VmosCloudApi] restartApp -> pkgName={pkg_name}, padCodes={pad_codes}"
        )
        result = self.request("POST", "/vcpcloud/api/padApi/restartApp", body=body)
        logger.info(f"[VmosCloudApi] restartApp 响应: {json.dumps(result, ensure_ascii=False)}")
        return result

    def query_task_detail(self, task_ids: List[int]) -> Dict[str, Any]:
        """
        查询实例操作任务详情。

        对应 API: POST /vcpcloud/api/padApi/padTaskDetail

        taskStatus 含义:
            1 = 执行中
            2 = 已完成（成功）
            3 = 已完成（成功）

        Args:
            task_ids: 任务 ID 列表（从 restartApp 等接口返回的 taskId）

        Returns:
            API 响应 dict，data 中包含每个任务的 taskStatus、taskResult 等
        """
        body = {"taskIds": task_ids}
        logger.info(f"[VmosCloudApi] padTaskDetail -> taskIds={task_ids}")
        result = self.request("POST", "/vcpcloud/api/padApi/padTaskDetail", body=body)
        logger.info(f"[VmosCloudApi] padTaskDetail 响应: {json.dumps(result, ensure_ascii=False)}")
        return result

    def simulate_click(
        self,
        pad_codes: List[str],
        x: int,
        y: int,
        width: int = 720,
        height: int = 1280,
        retry_on_freq_limit: bool = False,
    ) -> Dict[str, Any]:
        """
        模拟点击。可选：遇到 code 1218 "请勿频繁操作" 时等待 2s 重试一次。

        对应 API: POST /vcpcloud/api/padApi/simulateClick

        Args:
            pad_codes: 设备编码列表
            x: 点击目标 X 坐标（屏幕物理像素）
            y: 点击目标 Y 坐标（屏幕物理像素）
            width: 屏幕宽度（用于坐标归一化），默认 720
            height: 屏幕高度（用于坐标归一化），默认 1280
            retry_on_freq_limit: 遇到频率限制（code 1218）时是否自动重试，默认 False

        Returns:
            API 响应 dict
        """
        body = {
            "padCodes": pad_codes,
            "x": x,
            "y": y,
            "width": width,
            "height": height,
        }
        logger.info(
            f"[VmosCloudApi] simulateClick -> padCodes={pad_codes}, x={x}, y={y}"
        )
        result = self.request("POST", "/vcpcloud/api/padApi/simulateClick", body=body)
        logger.info(f"[VmosCloudApi] simulateClick 响应: {json.dumps(result, ensure_ascii=False)}")

        # 遇到 "请勿频繁操作"（code 1218）时等待 2s 重试一次（需显式开启）
        if retry_on_freq_limit and isinstance(result, dict) and result.get("code") == 1218:
            logger.warning(f"[VmosCloudApi] simulateClick 触发频率限制（code=1218），等待 2s 后重试")
            import time
            time.sleep(2.1)
            result = self.request("POST", "/vcpcloud/api/padApi/simulateClick", body=body)
            logger.info(f"[VmosCloudApi] simulateClick 重试响应: {json.dumps(result, ensure_ascii=False)}")

        return result

    def simulate_touch(
        self,
        pad_codes: List[str],
        positions: List[Dict[str, Any]],
        width: int = 720,
        height: int = 1280,
        point_count: int = 1,
    ) -> Dict[str, Any]:
        """
        模拟触控。

        对应 API: POST /vcpcloud/api/padApi/simulateTouch

        官方文档当前格式为 positions 对象数组，元素包含:
        - actionType: 0=按下, 1=抬起, 2=移动/触控中
        - x/y: 触控坐标
        - nextPositionWaitTime: 到下一个触点的等待毫秒数
        """
        body = {
            "padCodes": pad_codes,
            "width": width,
            "height": height,
            "pointCount": point_count,
            "positions": positions,
        }
        logger.info(
            "[VmosCloudApi] simulateTouch -> "
            f"padCodes={pad_codes}, pointCount={point_count}, positions={len(positions)}"
        )
        result = self.request("POST", "/vcpcloud/api/padApi/simulateTouch", body=body)
        logger.info(f"[VmosCloudApi] simulateTouch 响应: {json.dumps(result, ensure_ascii=False)}")
        return result

    def simulate_swipe(
        self,
        pad_codes: List[str],
        direction: str = "BOTTOM_TO_TOP",
        start_x: Optional[int] = None,
        start_y: Optional[int] = None,
        end_x: Optional[int] = None,
        end_y: Optional[int] = None,
        width: Optional[int] = 300,
        height: Optional[int] = 500,
    ) -> Dict[str, Any]:
        """
        模拟滑动。

        对应 API: POST /vcpcloud/api/padApi/simulateSwipe

        Args:
            pad_codes: 设备编码列表
            direction: 滑动方向
        """
        body = {
            "padCodes": pad_codes,
            "direction": direction,
        }
        if start_x is not None: body["startX"] = start_x
        if start_y is not None: body["startY"] = start_y
        if end_x is not None: body["endX"] = end_x
        if end_y is not None: body["endY"] = end_y
        if width is not None: body["width"] = width
        if height is not None: body["height"] = height
        logger.info(
            f"[VmosCloudApi] simulateSwipe -> padCodes={pad_codes}, direction={direction}"
        )
        result = self.request("POST", "/vcpcloud/api/padApi/simulateSwipe", body=body)
        logger.info(f"[VmosCloudApi] simulateSwipe 响应: {json.dumps(result, ensure_ascii=False)}")
        return result
