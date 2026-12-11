"""配置：读取 config.toml。文件不存在时写入默认配置。"""

from __future__ import annotations

import dataclasses
import logging
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, TypeVar

logger = logging.getLogger(__name__)

MODES = ("SUGGEST", "AUTO")

DEFAULT_CONFIG_TEXT = """\
# gv-vmos 配置文件

[vmos]
access_key = ""
secret_key = ""

# 窗口标题 → pad_code。界面上也可以临时修改。
[vmos.pad_codes]
# "GVvmos_013" = "AC32010000000"

[pokerai]
api_key = ""
base_url = "https://pokerai.bet"
decision_timeout_s = 4
pack_40bb_threshold_bb = 60

[capture]
interval_ms = 100
window_keyword = "GVvmos"

[alert]
feishu_webhook = ""

[app]
# SUGGEST = 仅建议；AUTO = 自动执行
default_mode = "SUGGEST"
"""


@dataclass(frozen=True)
class VmosConfig:
    access_key: str = ""
    secret_key: str = ""
    pad_codes: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class PokeraiConfig:
    api_key: str = ""
    base_url: str = "https://pokerai.bet"
    decision_timeout_s: float = 4.0
    pack_40bb_threshold_bb: float = 60.0


@dataclass(frozen=True)
class CaptureConfig:
    interval_ms: int = 100
    window_keyword: str = "GVvmos"


@dataclass(frozen=True)
class AlertConfig:
    feishu_webhook: str = ""


@dataclass(frozen=True)
class AppConfig:
    default_mode: str = "SUGGEST"


@dataclass(frozen=True)
class Config:
    vmos: VmosConfig = field(default_factory=VmosConfig)
    pokerai: PokeraiConfig = field(default_factory=PokeraiConfig)
    capture: CaptureConfig = field(default_factory=CaptureConfig)
    alert: AlertConfig = field(default_factory=AlertConfig)
    app: AppConfig = field(default_factory=AppConfig)


T = TypeVar("T")


def _build(cls: type[T], section: Any, name: str) -> T:
    if section is None:
        return cls()
    if not isinstance(section, Mapping):
        logger.warning("配置节 [%s] 不是表，使用默认值", name)
        return cls()
    known = {f.name for f in dataclasses.fields(cls)}  # type: ignore[arg-type]
    unknown = set(section) - known
    if unknown:
        logger.warning("配置节 [%s] 有未知项，已忽略：%s", name, sorted(unknown))
    return cls(**{k: v for k, v in section.items() if k in known})


def parse_config(text: str) -> Config:
    data = tomllib.loads(text)
    vmos = _build(VmosConfig, data.get("vmos"), "vmos")
    pad_codes = {str(k): str(v) for k, v in dict(vmos.pad_codes or {}).items()}
    vmos = dataclasses.replace(vmos, pad_codes=pad_codes)

    app = _build(AppConfig, data.get("app"), "app")
    if app.default_mode not in MODES:
        logger.warning("default_mode=%r 无效，改用 SUGGEST", app.default_mode)
        app = dataclasses.replace(app, default_mode="SUGGEST")

    return Config(
        vmos=vmos,
        pokerai=_build(PokeraiConfig, data.get("pokerai"), "pokerai"),
        capture=_build(CaptureConfig, data.get("capture"), "capture"),
        alert=_build(AlertConfig, data.get("alert"), "alert"),
        app=app,
    )


def load_config(path: Path) -> Config:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(DEFAULT_CONFIG_TEXT, encoding="utf-8")
        logger.info("已写入默认配置：%s", path)
    return parse_config(path.read_text(encoding="utf-8"))
