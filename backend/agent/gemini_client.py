"""Modular AI client abstraction and Google Gemini implementation."""

import base64
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from django.conf import settings
from google import genai
from google.genai import types


@dataclass
class ToolCallRequest:
    name: str
    args: dict[str, Any]
    thought_signature: str | None = None


@dataclass
class AIUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


@dataclass
class AIResponse:
    text: str
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    usage: AIUsage = field(default_factory=AIUsage)
    raw_parts: list[Any] = field(default_factory=list)


class BaseAIClient(ABC):
    """Provider-agnostic interface for tool-calling LLMs."""

    @abstractmethod
    def generate(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> AIResponse:
        raise NotImplementedError


def _to_gemini_declarations(tools: list[dict[str, Any]]) -> list[types.FunctionDeclaration]:
    decls: list[types.FunctionDeclaration] = []
    for t in tools:
        decls.append(
            types.FunctionDeclaration(
                name=t["name"],
                description=t["description"],
                parameters_json_schema=t["parameters"],
            )
        )
    return decls


def _to_gemini_contents(messages: list[dict[str, Any]]) -> list[types.Content]:
    contents: list[types.Content] = []
    for msg in messages:
        role = msg["role"]
        if role == "user":
            contents.append(
                types.Content(role="user", parts=[types.Part.from_text(text=msg["content"])])
            )
        elif role == "assistant":
            parts: list[types.Part] = []
            if msg.get("content"):
                parts.append(types.Part.from_text(text=msg["content"]))
            for tc in msg.get("tool_calls", []):
                part = types.Part.from_function_call(name=tc["name"], args=tc["args"])
                if tc.get("thought_signature"):
                    part.thought_signature = base64.b64decode(tc["thought_signature"])
                parts.append(part)
            if parts:
                contents.append(types.Content(role="model", parts=parts))
        elif role == "tool":
            contents.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_function_response(
                            name=msg["name"],
                            response={"result": msg["result"]},
                        )
                    ],
                )
            )
    return contents


class GeminiAIClient(BaseAIClient):
    """Google Gemini API implementation using google-genai SDK."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
        self.client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=20000),
        )

    def generate(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> AIResponse:
        decls = _to_gemini_declarations(tools)
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=[types.Tool(function_declarations=decls)] if decls else None,
            temperature=0.2,
        )
        contents = _to_gemini_contents(messages)
        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=config,
        )

        text_parts: list[str] = []
        tool_calls: list[ToolCallRequest] = []

        if response.candidates and response.candidates[0].content:
            for part in response.candidates[0].content.parts or []:
                if getattr(part, "text", None):
                    text_parts.append(part.text)
                if getattr(part, "function_call", None):
                    fc = part.function_call
                    raw_sig = getattr(part, "thought_signature", None)
                    sig_b64 = (
                        base64.b64encode(raw_sig).decode("ascii")
                        if isinstance(raw_sig, (bytes, bytearray))
                        else None
                    )
                    tool_calls.append(
                        ToolCallRequest(
                            name=fc.name,
                            args=dict(fc.args) if fc.args else {},
                            thought_signature=sig_b64,
                        )
                    )

        usage_meta = getattr(response, "usage_metadata", None)
        usage = AIUsage(
            input_tokens=int(getattr(usage_meta, "prompt_token_count", 0) or 0),
            output_tokens=int(getattr(usage_meta, "candidates_token_count", 0) or 0),
            total_tokens=int(getattr(usage_meta, "total_token_count", 0) or 0),
        )
        return AIResponse(text="\n".join(text_parts).strip(), tool_calls=tool_calls, usage=usage)
