"""配置：读取 config.toml。文件不存在时复制 config.template.toml 生成。"""

from __future__ import annotations

import dataclasses
import logging
import shutil
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, TypeVar

logger = logging.getLogger(__name__)

MODES = ("SUGGEST", "AUTO")



@dataclass(frozen=True)
class VmosCloudConfig:
    access_key: str = ""
    secret_key: str = ""
    api_host: str = "api.vmoscloud.com"


@dataclass(frozen=True)
class PokeraiConfig:
    api_key: str = ""
    base_url: str = "https://pokerai.bet"
    decision_timeout_s: float = 4.0
    postflop_timeout_s: float = 12.0


@dataclass(frozen=True)
class CaptureConfig:
    interval_ms: int = 100
    window_keyword: str = "GVvmos"
    debug: bool = False


@dataclass(frozen=True)
class AlertConfig:
    feishu_webhook: str = ""


@dataclass(frozen=True)
class ExecutorConfig:
    click_enabled: bool = False
    task_poll_interval_s: float = 1.0
    max_task_polls: int = 10


@dataclass(frozen=True)
class AppConfig:
    default_mode: str = "SUGGEST"
    show_log: bool = False


@dataclass(frozen=True)
class Config:
    vmoscloud: VmosCloudConfig = field(default_factory=VmosCloudConfig)
    pokerai: PokeraiConfig = field(default_factory=PokeraiConfig)
    capture: CaptureConfig = field(default_factory=CaptureConfig)
    alert: AlertConfig = field(default_factory=AlertConfig)
    executor: ExecutorConfig = field(default_factory=ExecutorConfig)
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
    app = _build(AppConfig, data.get("app"), "app")
    if app.default_mode not in MODES:
        logger.warning("default_mode=%r 无效，改用 SUGGEST", app.default_mode)
        app = dataclasses.replace(app, default_mode="SUGGEST")

    return Config(
        vmoscloud=_build(VmosCloudConfig, data.get("vmoscloud"), "vmoscloud"),
        pokerai=_build(PokeraiConfig, data.get("pokerai"), "pokerai"),
        capture=_build(CaptureConfig, data.get("capture"), "capture"),
        alert=_build(AlertConfig, data.get("alert"), "alert"),
        executor=_build(ExecutorConfig, data.get("executor"), "executor"),
        app=app,
    )


def load_config(path: Path, template: Path) -> Config:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(template, path)
        logger.info("没有找到配置文件，已从模板生成：%s", path)
    return parse_config(path.read_text(encoding="utf-8"))
