"""VMOS pad 映射：padName（窗口标题）→ padCode。
"""

from __future__ import annotations

import logging

from vmos.cloud_api import VmosCloudApiClient

logger = logging.getLogger(__name__)


def load_vmos_mapping(client: VmosCloudApiClient) -> dict[str, str]:
    """
    加载 VMOS pad 映射关系
    """
    vmos_mapping = {}
    try:
        logger.info("开始加载 VMOS pad 映射关系...")
        result = client.user_pad_list()
        if str(result.get("code")) != "200":
            logger.warning(
                f"userPadList 响应异常: code={result.get('code')} msg={result.get('msg')}"
            )

        for item in result.get("data", []) or []:
            pad_name = str(item.get("padName") or "").strip()
            pad_code = str(item.get("padCode") or "").strip()
            if pad_name and pad_code:
                vmos_mapping[pad_name] = pad_code

        logger.info(
            f"VMOS pad 映射初始化完成，共 {len(vmos_mapping)} 条"
        )
    except Exception as exc:
        logger.warning(f"初始化 VMOS pad 映射失败: {exc}")

    return vmos_mapping
