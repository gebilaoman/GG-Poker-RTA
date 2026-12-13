#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass, field
from typing import List, Any, Dict, Optional

from recognition.context.config import Config
from recognition.context.ggconf import GGConfig
from recognition.context.screen import ScreenConfig
from recognition.context.logger import LoggerConfig
from recognition.context.log_query import LogQueryConfig
from recognition.context.vmoscloud import VmosCloudConfig


@dataclass
class RedisConfig:
    """Redis 连接配置"""
    host: str = 'localhost'
    port: int = 6379
    db: int = 0
    password: str = None
    socket_timeout: int = 2
    max_retries: int = 3
    retry_delay: float = 0.1


@dataclass
class Context:
    screen: ScreenConfig = field(default_factory=ScreenConfig)
    ggconf: GGConfig = field(default_factory=GGConfig)
    logger: LoggerConfig = field(default_factory=LoggerConfig)
    log_query: LogQueryConfig = field(default_factory=LogQueryConfig)
    config: Config = field(default_factory=Config)
    redis_config: RedisConfig = field(default_factory=RedisConfig)
    vmoscloud: VmosCloudConfig = field(default_factory=VmosCloudConfig)

# 初始化 Context 对象
context = Context()

