"""Genie AI Agent orchestrator with multi-turn tool calling and safety enforcement."""

import json
import logging
import time
from typing import Any

from core.exceptions.errors import NotFoundError
from core.repositories.user_repo import UserRepository
from core.services.cart_service import get_cart
from pymongo.database import Database

from agent.conversation import get_or_create_conversation, save_conversation
from agent.gemini_client import BaseAIClient, GeminiAIClient
from agent.prompts import build_system_prompt
from agent.safety import is_explicit_user_confirmation, sanitize_untrusted_tool_output
from agent.tool_executor import (
    GENIE_TOOL_SCHEMAS,
    BaseToolExecutor,
    DirectServiceToolExecutor,
)

MAX_TOOL_ROUNDS = 8
logger = logging.getLogger(__name__)


def _format_ai_error(exc: Exception) -> str:
    """Map raw AI provider exceptions to concise, user-friendly messages."""
    msg = str(exc).lower()
    if "429" in msg or "resource_exhausted" in msg or "quota" in msg or "rate" in msg:
        return (
            "Genie is temporarily unavailable because the AI model's rate limit or "
            "daily quota has been reached. Please try again in a little while."
        )
    if "503" in msg or "unavailable" in msg or "overloaded" in msg:
        return "Genie's AI service is currently busy. Please try again in a few seconds."
    if "timeout" in msg or "timed out" in msg or "connect" in msg:
        return "Genie took too long to respond. Please try again."
    if "401" in msg or "403" in msg or "api_key" in msg or "not configured" in msg:
        return "Genie's AI service is not configured properly right now. Please contact support."
    return "I encountered a temporary issue communicating with the AI service. Please try again."


def _json_safe(obj: Any) -> Any:
    return json.loads(json.dumps(obj, default=str))


class GenieAgent:
    """Orchestrates natural-language food ordering through tool calling."""

    def __init__(
        self,
        ai_client: BaseAIClient | None = None,
        tool_executor: BaseToolExecutor | None = None,
        db: Database | None = None,
    ):
        self.db = db
        self.ai_client = ai_client or GeminiAIClient()
        self.tool_executor = tool_executor or DirectServiceToolExecutor(db=db)

    def handle_message(
        self,
        *,
        user_id: str,
        message: str,
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        t_start = time.perf_counter()
        user = UserRepository(self.db).find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found.")

        conv = get_or_create_conversation(user_id, conversation_id, db=self.db)
        messages: list[dict[str, Any]] = list(conv.get("messages", []))
        active_preview: dict[str, Any] | None = conv.get("active_preview")
        had_prior_preview = active_preview is not None

        messages.append({"role": "user", "content": message})

        tool_trace: list[dict[str, Any]] = []
        placed_order: dict[str, Any] | None = None
        total_usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
        reply_text = ""

        # Allow >2000 reconfirmation if user explicitly confirmed AND prior preview required it
        user_confirmed_this_turn = is_explicit_user_confirmation(message)

        for _ in range(MAX_TOOL_ROUNDS):
            system_prompt = build_system_prompt(user, active_preview=active_preview)
            try:
                ai_resp = self.ai_client.generate(
                    system_prompt=system_prompt,
                    messages=messages,
                    tools=GENIE_TOOL_SCHEMAS,
                )
            except Exception as exc:
                logger.warning("Genie AI generation failed: %s", exc)
                reply_text = _format_ai_error(exc)
                messages.append({"role": "assistant", "content": reply_text})
                break

            total_usage["input_tokens"] += ai_resp.usage.input_tokens
            total_usage["output_tokens"] += ai_resp.usage.output_tokens
            total_usage["total_tokens"] += ai_resp.usage.total_tokens

            if not ai_resp.tool_calls:
                reply_text = ai_resp.text or "How can I help with your order?"
                messages.append({"role": "assistant", "content": reply_text})
                break

            # Record assistant tool call turn
            messages.append(
                {
                    "role": "assistant",
                    "content": ai_resp.text,
                    "tool_calls": [
                        {
                            "name": tc.name,
                            "args": tc.args,
                            **(
                                {"thought_signature": tc.thought_signature}
                                if tc.thought_signature
                                else {}
                            ),
                        }
                        for tc in ai_resp.tool_calls
                    ],
                }
            )

            for tc in ai_resp.tool_calls:
                # Server-side confirmation gate: never allow place_order without prior preview + explicit confirmation
                if tc.name == "place_order":
                    if not had_prior_preview or not user_confirmed_this_turn:
                        result = {
                            "ok": False,
                            "code": "CONFIRMATION_REQUIRED",
                            "error": (
                                "Cannot place order without first showing the order preview "
                                "and receiving explicit user confirmation in a subsequent message."
                            ),
                            "duration_ms": 0.0,
                        }
                    else:
                        args = dict(tc.args)
                        if active_preview and active_preview.get("requires_reconfirmation"):
                            # Only pass reconfirmed_above_2000 if prior preview already warned user
                            args.setdefault("reconfirmed_above_2000", True)
                        result = self.tool_executor.execute(user_id, tc.name, args)
                else:
                    result = self.tool_executor.execute(user_id, tc.name, tc.args)

                sanitized_result = sanitize_untrusted_tool_output(tc.name, _json_safe(result))
                tool_trace.append(
                    {
                        "name": tc.name,
                        "args": tc.args,
                        "ok": result.get("ok", False),
                        "result": sanitized_result,
                        "duration_ms": result.get("duration_ms", 0.0),
                    }
                )

                if tc.name in ("add_to_cart", "update_cart_item") and result.get("ok"):
                    active_preview = None
                    had_prior_preview = False
                elif tc.name == "preview_order" and result.get("ok"):
                    active_preview = _json_safe(result["data"])
                elif tc.name == "place_order" and result.get("ok"):
                    placed_order = _json_safe(result["data"])
                    active_preview = None

                messages.append(
                    {
                        "role": "tool",
                        "name": tc.name,
                        "result": sanitized_result,
                    }
                )
        else:
            reply_text = (
                "I reached the maximum number of steps for this request. "
                "Please let me know how you would like to proceed."
            )
            messages.append({"role": "assistant", "content": reply_text})

        current_cart = _json_safe(get_cart(user_id, db=self.db))
        save_conversation(
            user_id=user_id,
            conversation_id=conv["conversation_id"],
            messages=messages,
            active_preview=active_preview,
            state={"last_order_id": placed_order["order_id"]}
            if placed_order
            else conv.get("state"),
            db=self.db,
        )

        return {
            "conversation_id": conv["conversation_id"],
            "reply": reply_text,
            "tool_calls": tool_trace,
            "cart": current_cart,
            "active_preview": active_preview,
            "order": placed_order,
            "usage": total_usage,
            "latency_ms": round((time.perf_counter() - t_start) * 1000, 2),
        }
