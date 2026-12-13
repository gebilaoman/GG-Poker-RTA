#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass, field

from recognition.context.config import Config
from recognition.context.ggconf import GGConfig


@dataclass
class Context:
    ggconf: GGConfig = field(default_factory=GGConfig)
    config: Config = field(default_factory=Config)

# 初始化 Context 对象
context = Context()
