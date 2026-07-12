"""recall_conversation — verbatim message retrieval for the agent (008.002).

Fully decoupled (008.5/phase11): reads conversation history through the
sanctioned SDK surface — ``ctx.conversations`` (read-only) and
``ctx.current_conversation_id`` (E6) — and imports nothing from ``luna.*``.
Single-owner install → all conversations belong to the owner; the query still
scopes by conversation and is ready for a real ``user_id`` filter if multi-user
lands.
"""

from __future__ import annotations

import uuid as _uuid
from typing import Any

# Roles that count as real conversation content (skip tool-call/tool-result rows
# unless explicitly requested).
_CONTENT_ROLES = ("user", "assistant")

# 034/phase01: an empty result must not read as "it never happened".
_EMPTY_NOTE = (
    "No messages matched this QUERY — absence of matches is NOT evidence the "
    "event didn't happen. Retry with different terms, or page through with "
    "offset/limit before concluding anything."
)


def _as_uuid(value: str) -> _uuid.UUID | None:
    try:
        return _uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


def make_recall_handler(ctx: Any):
    async def recall_conversation(
        query: str | None = None,
        scope: str = "current",
        conversation_id: str | None = None,
        offset: int = 0,
        limit: int = 20,
        order: str = "asc",
        include_tools: bool = False,
    ) -> dict[str, Any]:
        offset = max(0, int(offset or 0))
        roles = None if include_tools else _CONTENT_ROLES

        # Resolve target conversations.
        if conversation_id:
            cid = _as_uuid(conversation_id)
            if cid is None:
                return {"error": f"invalid conversation_id {conversation_id!r}"}
            target_ids: list[_uuid.UUID] = [cid]
        elif scope == "all":
            convs = await ctx.conversations.list()
            target_ids = [c.id for c in convs]
        else:  # current
            cur = ctx.current_conversation_id
            if cur is None:
                return {
                    "error": (
                        "no current conversation in context — pass an explicit "
                        "conversation_id or use scope='all'."
                    )
                }
            target_ids = [cur]

        if not target_ids:
            return {"messages": [], "count": 0, "note": _EMPTY_NOTE}

        msgs = await ctx.conversations.messages(
            target_ids,
            roles=roles,
            query=query,
            order=order,
            offset=offset,
            limit=limit,
        )

        # Total matching messages ignoring the window, when the core exposes it
        # (ConversationReader.count, 034/phase01). Older cores: unknown (None).
        total_in_scope: int | None = None
        counter = getattr(ctx.conversations, "count", None)
        if callable(counter):
            try:
                total_in_scope = int(await counter(target_ids, roles=roles, query=query))
            except Exception:  # noqa: BLE001 - window metadata must never break recall
                total_in_scope = None

        if not msgs:
            result: dict[str, Any] = {"messages": [], "count": 0, "note": _EMPTY_NOTE}
            if total_in_scope:
                # Matches exist outside this window (e.g. offset past the end).
                result["note"] = (
                    f"This WINDOW is empty, but {total_in_scope} message(s) match "
                    "in scope — adjust offset/limit. " + _EMPTY_NOTE
                )
                result["window"] = {
                    "offset": offset,
                    "limit": limit,
                    "returned": 0,
                    "total_in_scope": total_in_scope,
                }
            return result

        out = []
        for i, m in enumerate(msgs):
            out.append(
                {
                    "conversation_id": str(m.conversation_id),
                    "conversation_title": m.conversation_title,
                    "seq": offset + i + 1,
                    "role": m.role,
                    "author": "you" if m.role == "user" else "agent",
                    "created_at": m.created_at.isoformat() if m.created_at else None,
                    "content": m.content or "",
                }
            )
        result = {
            "messages": out,
            "count": len(out),
            "window": {
                "offset": offset,
                "limit": limit,
                "returned": len(out),
                "total_in_scope": total_in_scope,
            },
        }
        if total_in_scope is not None and len(out) < total_in_scope:
            result["note"] = (
                f"PARTIAL WINDOW — {len(out)} of {total_in_scope} messages in scope. "
                "Do NOT treat this as the entire conversation, and NEVER conclude "
                "something was not said from it: search with query=<keyword> or "
                "page with offset/limit before any negative claim."
            )
        elif total_in_scope is None and len(out) == limit:
            result["note"] = (
                "Window is full and the total in scope is unknown — more messages "
                "may exist. Do NOT treat this as the entire conversation."
            )
        return result

    return recall_conversation
