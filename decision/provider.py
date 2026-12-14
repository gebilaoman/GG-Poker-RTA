"""决策接口：DecisionContext → Decision。

v1 背后是 pokerai：
- preflop：POST /v1/gto/preflop（扣 1 次预解配额，不重试）。
- flop：单挑、SRP / 3BET / 4BET / LIMP。POST /v1/gto/flop/tree（每手 1 次，扣费，缓存）
  → POST /v1/gto/flop/node（免费，可重试）。
- turn / river：还没有接入，兜底。

任何失败都不抛异常，返回兜底动作，原因写在 Decision.fallback_reason。
"""

from __future__ import annotations

import dataclasses
import logging
import time
from typing import Optional, Protocol

from decision.client import ApiError, PokeraiClient
from decision.context import Decision, DecisionContext
from decision.fallback import FallbackReason, fallback_decision
from decision.hand_cache import HandCache
from decision.postflop import classify_spot, flop_tree_request, node_path, real_amount
from decision.selector import fit_amount, select
from decision.translator import TranslateError, preflop_request
from infra.config import PokeraiConfig

logger = logging.getLogger(__name__)

PREFLOP_PATH = "/v1/gto/preflop"
FLOP_TREE_PATH = "/v1/gto/flop/tree"
FLOP_NODE_PATH = "/v1/gto/flop/node"


class DecisionProvider(Protocol):
    def decide(self, ctx: DecisionContext) -> Decision: ...


class PokeraiDecisionProvider:
    def __init__(self, config: PokeraiConfig, client: Optional[PokeraiClient] = None) -> None:
        self._config = config
        self._client = client or PokeraiClient(config.api_key, config.base_url)
        self._trees = HandCache()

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
        if ctx.street != "preflop":
            return fallback_decision(ctx, FallbackReason.UNSUPPORTED_STREET, ctx.street)

        body = preflop_request(ctx, self._config.pack_40bb_threshold_bb)
        data = self._client.post(PREFLOP_PATH, body, timeout_s=self._config.decision_timeout_s)
        decision = select(data.get("strategy") or [])
        if decision is None:
            return fallback_decision(ctx, FallbackReason.EMPTY_STRATEGY)
        decision = dataclasses.replace(decision, detail=f"{data.get('situation', '')} {body['preflop_pack']}".strip())
        return fit_amount(decision, ctx.min_raise_to_bb, ctx.max_raise_to_bb)

    def _fetch_tree(self, body):
        """取 flop 树。404（没有数据）也扣配额，所以同样缓存，同一手牌不再请求。"""
        try:
            return self._client.post(FLOP_TREE_PATH, body, timeout_s=self._config.decision_timeout_s)
        except ApiError as e:
            if e.reason == FallbackReason.CACHE_MISS:
                return {"_miss": e.detail}
            raise

    def _decide_flop(self, ctx: DecisionContext) -> Decision:
        if not ctx.hole_cards:
            return fallback_decision(ctx, FallbackReason.NO_HERO_CARDS)
        deadline = time.monotonic() + self._config.decision_timeout_s
        spot = classify_spot(ctx)
        body = flop_tree_request(ctx, spot, self._config.pack_40bb_threshold_bb)
        tree = self._trees.get_or_fetch(HandCache.key(ctx.game_id, body), lambda: self._fetch_tree(body))
        if "_miss" in tree:
            raise ApiError(FallbackReason.CACHE_MISS, 404, f"{tree['_miss']}（本手已缓存）")
        path = node_path(ctx, tree.get("nodes") or [], float(tree.get("pot") or 0))
        token = next(n["token"] for n in tree["nodes"] if n.get("node") == path)
        remaining = max(0.5, deadline - time.monotonic())
        data = self._client.post(FLOP_NODE_PATH, {"node": token, "hole_cards": ctx.hole_cards},
                                 timeout_s=remaining, retry=True)
        decision = select(data.get("strategy") or [])
        if decision is None:
            return fallback_decision(ctx, FallbackReason.EMPTY_STRATEGY, path)
        if decision.action in ("bet", "raise"):
            if decision.allin and ctx.max_raise_to_bb is not None:
                amount = ctx.max_raise_to_bb
            else:
                sizing = next((float(s["sizing_pot"]) for s in data["strategy"]
                               if s.get("action") == decision.action and s.get("amount_bb") == decision.amount_bb
                               and s.get("sizing_pot") is not None), None)
                if sizing is None:
                    return fallback_decision(ctx, FallbackReason.EMPTY_STRATEGY, f"{path} 缺 sizing_pot")
                amount = real_amount(ctx, sizing)
            decision = dataclasses.replace(decision, amount_bb=round(amount, 2))
        decision = dataclasses.replace(decision, detail=f"{spot.pot_type} {path}")
        return fit_amount(decision, ctx.min_raise_to_bb, ctx.max_raise_to_bb)
