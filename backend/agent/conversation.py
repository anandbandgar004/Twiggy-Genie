"""Conversation persistence helpers for Genie."""

import uuid
from datetime import datetime, timezone
from typing import Any

from core.exceptions.errors import NotFoundError
from core.repositories.conversation_repo import ConversationRepository
from pymongo.database import Database


def get_or_create_conversation(
    user_id: str,
    conversation_id: str | None = None,
    db: Database | None = None,
) -> dict[str, Any]:
    repo = ConversationRepository(db)
    if conversation_id:
        conv = repo.find_by_id_and_user(conversation_id, user_id)
        if not conv:
            raise NotFoundError(f"Conversation '{conversation_id}' not found.")
        return conv

    new_id = f"CONV-{uuid.uuid4().hex[:12].upper()}"
    return repo.create(
        {
            "conversation_id": new_id,
            "user_id": user_id,
            "messages": [],
            "active_preview": None,
            "state": {},
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
    )


def save_conversation(
    user_id: str,
    conversation_id: str,
    messages: list[dict[str, Any]],
    active_preview: dict[str, Any] | None = None,
    state: dict[str, Any] | None = None,
    db: Database | None = None,
) -> dict[str, Any] | None:
    return ConversationRepository(db).update_state(
        conversation_id=conversation_id,
        user_id=user_id,
        messages=messages,
        active_preview=active_preview,
        state=state,
    )


def list_user_conversations(user_id: str, db: Database | None = None) -> list[dict[str, Any]]:
    return ConversationRepository(db).list_by_user(user_id)
