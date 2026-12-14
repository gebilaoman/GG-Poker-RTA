"""每手牌缓存 flop 树，避免同一手牌重复扣费。

flop/tree 每次扣 1 次预解配额；同一手牌 flop 上 hero 可能行动多次，
各次用同一棵树的不同节点（flop/node 免费）。
"""

from __future__ import annotations

import json
import threading
from collections import OrderedDict
from typing import Any, Callable, Dict, Hashable, Tuple


class HandCache:
    def __init__(self, max_items: int = 32) -> None:
        self._items: "OrderedDict[Hashable, Dict[str, Any]]" = OrderedDict()
        self._max = max_items
        self._lock = threading.Lock()

    @staticmethod
    def key(game_id: str, request: Dict[str, Any]) -> Tuple[str, str]:
        return game_id, json.dumps(request, sort_keys=True)

    def get_or_fetch(self, key: Hashable, fetch: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
        with self._lock:
            if key in self._items:
                self._items.move_to_end(key)
                return self._items[key]
        value = fetch()  # 出错时不缓存
        with self._lock:
            self._items[key] = value
            self._items.move_to_end(key)
            while len(self._items) > self._max:
                self._items.popitem(last=False)
        return value

    def __len__(self) -> int:
        return len(self._items)
