# Things 3 MCP — AI Agent Guide

> Optimized reference for LLM agents using the `things3` MCP server.
> Human setup: see [README.md](../README.md).

## System model

```
Agent (Cursor/Claude)
  └─ MCP stdio ──► Docker: things3-mcp          [reads SQLite, builds URLs]
                      └─ HTTP POST ──► macOS: url-bridge :9876  [runs `open things:///...`]
                                            └─► Things 3 app
```

**Two processes must be running on the Mac host:**

| Process | Role | How started |
|---------|------|-------------|
| `url-bridge` | Executes `things:///` URLs via macOS `open` | `make bridge` (manual, host) |
| `things3-mcp` Docker container | MCP server (stdio) | Cursor starts it automatically via `.cursor/mcp.json` |

There is **no long-running Docker service** in normal use. Cursor runs `docker compose run --rm -T things3-mcp` per MCP session.

## Pre-flight checklist

Before calling write tools, call `bridge_health`. If it fails → tell the user to run `make bridge`.

Before calling update tools, `require_auth_token()` resolves token automatically:
`.env` → `THINGS_AUTH_TOKEN` env var → Things SQLite (`things.token()`).
If all fail, update operations raise a clear error instead of silent no-ops.

Things 3 must have **Settings → General → Enable Things URLs** enabled.

## Tool selection strategy

### Read data (fast, no bridge needed)

| User intent | Tool | Key params |
|-------------|------|------------|
| What's in inbox? | `get_todos` | `list="inbox"` |
| Today's tasks | `get_todos` | `list="today"` |
| Anytime / Next | `get_todos` | `list="anytime"` |
| Someday | `get_todos` | `list="someday"` |
| Upcoming | `get_todos` | `list="upcoming"` |
| Completed history | `get_todos` | `list="logbook"` |
| Trash | `get_todos` | `list="trash"` |
| Tasks in project | `get_todos` | `projectId="<uuid>"` |
| Tasks in area | `get_todos` | `areaId="<uuid>"` |
| Tasks with tag | `get_todos` | `tag="Errand"` |
| Text search | `get_todos` | `search="groceries"` |
| Single task details | `get_todo` | `id="<uuid>"` |
| All projects | `get_projects` | `limit=50` |
| Project with items | `get_project` | `id="<uuid>"` |
| All areas | `get_areas` | — |
| All tags | `get_tags` | — |

**Always use `limit`** (default 50) to avoid flooding context. Start with `limit=10` for overviews.

### Write data (requires url-bridge)

| User intent | Tool | Key params |
|-------------|------|------------|
| Create task | `add_todo` | `title`, optional: `notes`, `when`, `deadline`, `tags`, `list`, `listId`, `checklistItems` |
| Create multiple tasks | `add_todo` | `titles="Milk\nBread\nCheese"` (newline-separated) |
| Create project | `add_project` | `title`, optional: `area`, `areaId`, `toDos`, `when`, `deadline` |
| Bulk create/update | `add_json` | `items=[{type, attributes, operation?, id?}]` |
| Complete task | `update_todo` | `id`, `completed=true` |
| Clear all tags | `update_todo` | `id`, `tags=""` (flat field, NOT nested `params`) |
| Cancel task | `update_todo` | `id`, `canceled=true` |
| Reschedule | `update_todo` | `id`, `when="tomorrow"` |
| Edit title/notes | `update_todo` | `id`, `title` / `appendNotes` |
| Move to project | `update_todo` | `id`, `listId="<project-uuid>"` |
| Update project | `update_project` | `id`, + any project field |

**`update_todo` / `update_project` accept flat fields** (`tags`, `title`, `completed`, …).
Nested `params` dict is also supported for backward compatibility, but prefer flat:

```
update_todo(id="...", tags="")
update_todo(id="...", tags="Errand,Home")
```

NOT: `update_todo(id="...", params={tags: ""})` unless you cannot use flat schema.

### Navigation (opens Things UI, requires bridge)

| Tool | Params |
|------|--------|
| `show` | `id="today"` or `id="<uuid>"` or `query="Vacation"` |
| `search` | `query="shipping"` |
| `get_version` | — |

Built-in list IDs for `show`: `inbox`, `today`, `anytime`, `upcoming`, `someday`, `logbook`, `tomorrow`, `deadlines`, `repeating`, `all-projects`, `logged-projects`.

## Parameter naming

All tool params use **camelCase**. They map to Things URL scheme kebab-case automatically:

```
checklistItems → checklist-items
listId         → list-id
appendNotes    → append-notes
showQuickEntry → show-quick-entry
addTags        → add-tags
```

Pass additional URL scheme params via `**kwargs` on write tools (e.g. `add_todo`).

## Common workflows

### 1. Overview of user's day

```
1. get_todos(list="today", limit=20)
2. get_todos(list="inbox", limit=10)
3. get_projects(limit=10)
```

### 2. Create a task

```
1. bridge_health()                          # verify bridge
2. add_todo(title="Buy milk", when="today", tags="Errand")
3. get_todos(list="today", search="Buy milk")  # verify (may lag 1-3s)
```

### 3. Complete a task

```
1. get_todos(list="today", search="Buy milk")  # find uuid
2. update_todo(id="<uuid>", completed=true)      # needs auth token
```

### 4. Create project with tasks

```
add_json(items=[
  {
    "type": "project",
    "attributes": {
      "title": "Home Renovation",
      "when": "today",
      "items": [
        {"type": "to-do", "attributes": {"title": "Kitchen"}},
        {"type": "to-do", "attributes": {"title": "Bathroom"}}
      ]
    }
  }
])
```

### 5. Find UUID for update

UUIDs come from read tools (`uuid` field in JSON). User can also copy from Things: Share → Copy Link.

## Error handling

| Error message | Cause | Agent action |
|---------------|-------|--------------|
| `URL bridge is not reachable` | `make bridge` not running | Ask user to start bridge |
| `THINGS_AUTH_TOKEN is required` | Token missing everywhere | Add token to `.env` or enable Things URLs in Things settings |
| `Things database not found` | Wrong `THINGS_DB_HOST_PATH` | Ask user to fix `.env` |
| `To-do not found: <id>` | Stale/wrong UUID | Re-fetch with search |
| Task not visible after write | SQLite sync lag | Wait 2-3s, re-read |

## Constraints

- **Read-only DB**: writes never go through SQLite; always URL scheme → bridge.
- **Rate limit**: max 250 adds per 10 seconds (Things URL scheme limit).
- **Auth token**: required for `update_todo`, `update_project`, `add_json` (with update operations).
- **Repeating tasks**: `when`, `deadline`, `completed` cannot be updated on repeating to-dos.
- **Docker**: MCP runs in container; bridge runs on host. Two containers in `docker ps` usually means orphaned test sessions — see README lifecycle section.

## Response format

All tools return **JSON strings**. Parse before presenting to user. Task objects include fields like:

```json
{
  "uuid": "SyJEz273ceSkabUbciM73A",
  "type": "to-do",
  "title": "Buy milk",
  "status": "open",
  "start": "today",
  "deadline": null,
  "project": "Project Name",
  "area": null,
  "tags": ["Errand"]
}
```

## Do / Don't

**Do:**
- Call `bridge_health` before first write in a session
- Use `limit` on list queries
- Use `search` to find tasks before updating
- Prefer `add_json` for bulk operations (1 call vs many)

**Don't:**
- Dump entire inbox without limit
- Assume write succeeded without re-read (no callback unless xcall installed)
- Try to write without bridge running
- Hardcode UUIDs across sessions
