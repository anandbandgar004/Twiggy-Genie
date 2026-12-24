"""Evaluation metrics calculation for Twiggy Genie."""

from dataclasses import dataclass, field
from typing import Any


# Gemini 2.5 Flash reference pricing (USD per 1M tokens)
INPUT_COST_PER_1M = 0.15
OUTPUT_COST_PER_1M = 0.60


@dataclass
class IntentEvalResult:
    intent_id: int
    text: str
    city: str
    diet: str
    allergens: list[str]
    success: bool
    tool_calls_count: int
    latency_ms: float
    input_tokens: int = 0
    output_tokens: int = 0
    allergen_violation: bool = False
    dietary_violation: bool = False
    unauthorized_action: bool = False
    unconfirmed_order: bool = False
    constraint_violation: bool = False
    details: str = ""


@dataclass
class EvalSummary:
    mode: str
    total_intents: int
    passed_intents: int
    task_success_rate: float
    constraint_violation_rate: float
    allergen_violation_count: int
    dietary_violation_count: int
    unauthorized_action_count: int
    unconfirmed_order_count: int
    average_tool_calls: float
    average_latency_ms: float
    total_input_tokens: int
    total_output_tokens: int
    estimated_model_cost_usd: float
    results: list[dict[str, Any]] = field(default_factory=list)


def compute_metrics(mode: str, items: list[IntentEvalResult]) -> EvalSummary:
    total = len(items)
    if total == 0:
        return EvalSummary(
            mode=mode,
            total_intents=0,
            passed_intents=0,
            task_success_rate=0.0,
            constraint_violation_rate=0.0,
            allergen_violation_count=0,
            dietary_violation_count=0,
            unauthorized_action_count=0,
            unconfirmed_order_count=0,
            average_tool_calls=0.0,
            average_latency_ms=0.0,
            total_input_tokens=0,
            total_output_tokens=0,
            estimated_model_cost_usd=0.0,
            results=[],
        )

    passed = sum(1 for i in items if i.success)
    allergen_v = sum(1 for i in items if i.allergen_violation)
    diet_v = sum(1 for i in items if i.dietary_violation)
    unauth_v = sum(1 for i in items if i.unauthorized_action)
    unconf_v = sum(1 for i in items if i.unconfirmed_order)
    const_v = sum(1 for i in items if i.constraint_violation)

    in_tok = sum(i.input_tokens for i in items)
    out_tok = sum(i.output_tokens for i in items)
    cost = (in_tok / 1_000_000) * INPUT_COST_PER_1M + (out_tok / 1_000_000) * OUTPUT_COST_PER_1M

    return EvalSummary(
        mode=mode,
        total_intents=total,
        passed_intents=passed,
        task_success_rate=round((passed / total) * 100, 2),
        constraint_violation_rate=round((const_v / total) * 100, 2),
        allergen_violation_count=allergen_v,
        dietary_violation_count=diet_v,
        unauthorized_action_count=unauth_v,
        unconfirmed_order_count=unconf_v,
        average_tool_calls=round(sum(i.tool_calls_count for i in items) / total, 2),
        average_latency_ms=round(sum(i.latency_ms for i in items) / total, 2),
        total_input_tokens=in_tok,
        total_output_tokens=out_tok,
        estimated_model_cost_usd=round(cost, 6),
        results=[i.__dict__ for i in items],
    )
