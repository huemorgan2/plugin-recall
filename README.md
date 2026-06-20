# plugin-recall

Verbatim conversation **recall** for the [Luna](https://github.com/huemorgan2) agent.

Gives the agent a way back to the **exact earlier words** of a conversation, so a
condensed recap is never the only thing it can see.

## Tool

`recall_conversation` — retrieve verbatim past messages.

| Param | Type | Default | Meaning |
|---|---|---|---|
| `query` | string | – | Case-insensitive substring match on message content. |
| `scope` | `current` \| `all` | `current` | Current conversation, or the owner's other conversations too. |
| `conversation_id` | string | – | Target a specific conversation. |
| `offset` / `limit` | int | `0` / `20` | Range fetch (limit clamped 1–100). |
| `order` | `asc` \| `desc` | `asc` | Chronological order. |
| `include_tools` | bool | `false` | Include tool-call / tool-result rows. |

Returns a compact list with `role`, `author`, `created_at`, and verbatim `content`.
Read-only and ungated (`auto_approve`).

## Built on `luna_sdk` v0

No `import luna.*`. History is read through **enabler E6** — the sanctioned,
read-only conversation surface:

- `ctx.conversations` — list conversations, read messages (returns plain
  dataclasses, never ORM rows).
- `ctx.current_conversation_id` — the active conversation, replacing any reach
  into runtime internals.

## Install

Available on the official Luna marketplace
(`https://luna-marketplaces.onrender.com/mp/official/`). Install from Luna →
Marketplace.

## License

MIT — see [LICENSE](./LICENSE).
