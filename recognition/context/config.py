#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass


@dataclass
class Config:
    """配置"""
    client_id: str = ''  # 客户端ID
    whoami: str = ''  # 客户端ID
