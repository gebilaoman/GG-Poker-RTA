"""决策接口：DecisionContext → Decision。

v1 背后是 pokerai：
- preflop：POST /v1/gto/preflop（扣 1 次预解配额，不重试）。
- flop / turn / river：还没有接入，兜底。

任何失败都不抛异常，返回兜底动作，原因写在 Decision.fallback_reason。
"""

from __future__ import annotations

import dataclasses
import logging
from typing import Optional, Protocol

from decision.client import ApiError, PokeraiClient
from decision.context import Decision, DecisionContext
from decision.fallback import FallbackReason, fallback_decision
from decision.selector import fit_amount, select
from decision.translator import TranslateError, preflop_request
from infra.config import PokeraiConfig

logger = logging.getLogger(__name__)

PREFLOP_PATH = "/v1/gto/preflop"


class DecisionProvider(Protocol):
    def decide(self, ctx: DecisionContext) -> Decision: ...


class PokeraiDecisionProvider:
    def __init__(self, config: PokeraiConfig, client: Optional[PokeraiClient] = None) -> None:
        self._config = config
        self._client = client or PokeraiClient(config.api_key, config.base_url)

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
        if ctx.street != "preflop":
            return fallback_decision(ctx, FallbackReason.UNSUPPORTED_STREET, ctx.street)

        body = preflop_request(ctx, self._config.pack_40bb_threshold_bb)
        data = self._client.post(PREFLOP_PATH, body, timeout_s=self._config.decision_timeout_s)
        decision = select(data.get("strategy") or [])
        if decision is None:
            return fallback_decision(ctx, FallbackReason.EMPTY_STRATEGY)
        decision = dataclasses.replace(decision, detail=f"{data.get('situation', '')} {body['preflop_pack']}".strip())
        return fit_amount(decision, ctx.min_raise_to_bb, ctx.max_raise_to_bb)
