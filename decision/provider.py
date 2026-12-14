"""决策接口：DecisionContext → Decision。

v1 背后是 pokerai：
- preflop：POST /v1/gto/preflop（扣 1 次预解配额，不重试）。
- flop：单挑、SRP / 3BET / 4BET / LIMP。POST /v1/gto/flop/tree（每手 1 次，扣费，缓存）
  → POST /v1/gto/flop/node（免费，可重试）。
- turn / river：持久翻后缓存。先查免费的 coverage，有这个根才付费查询；
  根和每次选牌各扣 1 次 cache 配额，读节点免费（见 decision.postflop_cache）。

任何失败都不抛异常，返回兜底动作，原因写在 Decision.fallback_reason。
"""

from __future__ import annotations

import dataclasses
import logging
import time
from typing import Any, Dict, List, Optional, Protocol

from decision.client import ApiError, PokeraiClient
from decision.context import Decision, DecisionContext
from decision.fallback import FallbackReason, fallback_decision
from decision.hand_cache import HandCache
from decision.postflop import classify_spot, flop_tree_request, node_path, real_amount
from decision.postflop_cache import COVERAGE_PATH, QUERY_PATH, is_covered, root_request, walk_to_hero
from decision.selector import fit_amount, select
from decision.translator import TranslateError, choose_preflop_pack, preflop_request
from infra.config import PokeraiConfig

logger = logging.getLogger(__name__)

PREFLOP_PATH = "/v1/gto/preflop"
FLOP_TREE_PATH = "/v1/gto/flop/tree"
FLOP_NODE_PATH = "/v1/gto/flop/node"
MAX_COVERAGE_PAGES = 5
PAID_MIN_TIMEOUT_S = 10.0


class DecisionProvider(Protocol):
    def decide(self, ctx: DecisionContext) -> Decision: ...


class PokeraiDecisionProvider:
    def __init__(self, config: PokeraiConfig, client: Optional[PokeraiClient] = None) -> None:
        self._config = config
        self._client = client or PokeraiClient(config.api_key, config.base_url)
        self._requests = HandCache(max_items=256)   # 每手牌的请求结果（树、节点、选牌）
        self._coverage = HandCache(max_items=64)    # (flop 牌面, pack) → coverage 列表

    def decide(self, ctx: DecisionContext) -> Decision:
        tag = f"[{ctx.trace_id}_{ctx.game_id}_{ctx.street}]"
        try:
            decision = self._decide(ctx)
        except TranslateError as e:
            decision = fallback_decision(ctx, e.reason, e.detail)
        except ApiError as e:
            decision = fallback_decision(ctx, e.reason, e.detail)
        except Exception as e:  # 决策出错不能影响识别循环
            logger.exception(f"{tag} 决策出错")
            decision = fallback_decision(ctx, FallbackReason.API_ERROR, type(e).__name__)

        if decision.source == "fallback":
            logger.info(f"{tag} hero={ctx.hero_position} {ctx.hole_cards} 兜底 {decision.action} "
                        f"原因={decision.fallback_reason} {decision.detail}")
        else:
            logger.info(f"{tag} hero={ctx.hero_position} {ctx.hole_cards} 决策 {decision.action} "
                        f"{decision.amount_bb or ''} seed={decision.seed} {decision.detail}")
        return decision

    def _decide(self, ctx: DecisionContext) -> Decision:
        if ctx.street == "flop":
            return self._decide_flop(ctx)
        if ctx.street in ("turn", "river"):
            return self._decide_cached(ctx)
        if ctx.street != "preflop":
            return fallback_decision(ctx, FallbackReason.UNSUPPORTED_STREET, ctx.street)

        body = preflop_request(ctx, self._config.pack_40bb_threshold_bb)
        data = self._client.post(PREFLOP_PATH, body, timeout_s=self._config.decision_timeout_s)
        decision = select(data.get("strategy") or [])
        if decision is None:
            return fallback_decision(ctx, FallbackReason.EMPTY_STRATEGY)
        decision = dataclasses.replace(decision, detail=f"{data.get('situation', '')} {body['preflop_pack']}".strip())
        return fit_amount(decision, ctx.min_raise_to_bb, ctx.max_raise_to_bb)

    def _paid_once(self, ctx: DecisionContext, path: str, body: Dict[str, Any], timeout_s: float) -> Dict[str, Any]:
        """扣费请求：每手牌同一请求只发一次，不重试。

        - 404（没有数据）也扣配额，结果同样缓存。
        - 超时时服务端可能已经扣费，本手不再请求，避免重复扣费。
        - 至少等 PAID_MIN_TIMEOUT_S 秒，不按决策剩余时间截断。
        """
        def fetch() -> Dict[str, Any]:
            try:
                return self._client.post(path, body, timeout_s=max(timeout_s, PAID_MIN_TIMEOUT_S))
            except ApiError as e:
                if e.reason in (FallbackReason.CACHE_MISS, FallbackReason.API_TIMEOUT):
                    return {"_failed": e.reason.value, "_detail": e.detail}
                raise

        data = self._requests.get_or_fetch(HandCache.key(ctx.game_id, {"path": path, **body}), fetch)
        if "_failed" in data:
            raise ApiError(FallbackReason(data["_failed"]), None, f"{data['_detail']}（本手不再请求）")
        return data

    def _decide_flop(self, ctx: DecisionContext) -> Decision:
        if not ctx.hole_cards:
            return fallback_decision(ctx, FallbackReason.NO_HERO_CARDS)
        deadline = time.monotonic() + self._config.decision_timeout_s
        spot = classify_spot(ctx)
        body = flop_tree_request(ctx, spot, self._config.pack_40bb_threshold_bb)
        tree = self._paid_once(ctx, FLOP_TREE_PATH, body, self._config.decision_timeout_s)
        path = node_path(ctx, tree.get("nodes") or [], float(tree.get("pot") or 0))
        token = next(n["token"] for n in tree["nodes"] if n.get("node") == path)
        data = self._client.post(FLOP_NODE_PATH, {"node": token, "hole_cards": ctx.hole_cards},
                                 timeout_s=_remaining(deadline), retry=True)
        return self._postflop_decision(ctx, data.get("strategy") or [], f"{spot.pot_type} {path}")

    def _decide_cached(self, ctx: DecisionContext) -> Decision:
        """turn / river：持久翻后缓存。"""
        if not ctx.hole_cards:
            return fallback_decision(ctx, FallbackReason.NO_HERO_CARDS)
        deadline = time.monotonic() + self._config.postflop_timeout_s
        spot = classify_spot(ctx)
        pack = choose_preflop_pack(ctx, self._config.pack_40bb_threshold_bb)
        items = self._coverage.get_or_fetch(("coverage", ctx.board[:6], pack),
                                            lambda: self._fetch_coverage(ctx.board[:6], pack, deadline))
        if not is_covered(items, spot, pack):
            return fallback_decision(ctx, FallbackReason.CACHE_MISS,
                                     f"coverage 没有 {spot.pot_type} {spot.positions} {pack}")

        def request(body: Dict[str, Any], paid: bool) -> Dict[str, Any]:
            if paid:
                return self._paid_once(ctx, QUERY_PATH, body, _remaining(deadline))
            return self._requests.get_or_fetch(
                HandCache.key(ctx.game_id, {"path": QUERY_PATH, **body}),
                lambda: self._client.post(QUERY_PATH, body, timeout_s=_remaining(deadline), retry=True))

        root = request(root_request(ctx, spot, pack), True)
        node = walk_to_hero(ctx, root, request)
        return self._postflop_decision(ctx, node.get("strategy") or [], f"{spot.pot_type} {node.get('node')}")

    def _fetch_coverage(self, board: str, pack: str, deadline: float) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        cursor = None
        for _ in range(MAX_COVERAGE_PAGES):
            params = {"preflop_pack": pack, "board": board, "limit": "200"}
            if cursor:
                params["cursor"] = cursor
            data = self._client.get(COVERAGE_PATH, params, timeout_s=_remaining(deadline))
            items.extend(data.get("items") or [])
            cursor = data.get("next_cursor")
            if not cursor:
                break
        return items

    def _postflop_decision(self, ctx: DecisionContext, strategy: List[Dict[str, Any]], detail: str) -> Decision:
        """按频率选动作；bet / raise 用 sizing_pot 乘以牌桌底池换成牌桌金额。"""
        decision = select(strategy)
        if decision is None:
            return fallback_decision(ctx, FallbackReason.EMPTY_STRATEGY, detail)
        if decision.action in ("bet", "raise"):
            if decision.allin and ctx.max_raise_to_bb is not None:
                amount = ctx.max_raise_to_bb
            else:
                sizing = next((float(s["sizing_pot"]) for s in strategy
                               if s.get("action") == decision.action and s.get("amount_bb") == decision.amount_bb
                               and s.get("sizing_pot") is not None), None)
                if sizing is None:
                    return fallback_decision(ctx, FallbackReason.EMPTY_STRATEGY, f"{detail} 缺 sizing_pot")
                amount = real_amount(ctx, sizing)
            decision = dataclasses.replace(decision, amount_bb=round(amount, 2))
        decision = dataclasses.replace(decision, detail=detail)
        return fit_amount(decision, ctx.min_raise_to_bb, ctx.max_raise_to_bb)


def _remaining(deadline: float) -> float:
    return max(0.5, deadline - time.monotonic())
