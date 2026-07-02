import json
from typing import Any

import things

from things3_mcp.config import get_db_path

_db_kwargs: dict[str, Any] | None = None


def _db() -> dict[str, Any]:
    global _db_kwargs
    if _db_kwargs is None:
        _db_kwargs = {"filepath": get_db_path()}
    return _db_kwargs


def _limit(items: list[dict], limit: int | None) -> list[dict]:
    if limit is None or limit <= 0:
        return items
    return items[:limit]


def _serialize(item: Any) -> dict:
    if isinstance(item, dict):
        data = item
    elif hasattr(item, "_asdict"):
        data = item._asdict()
    else:
        data = dict(item)
    return _enrich_tags(data)


def _enrich_tags(item: dict) -> dict:
    """Attach tag title lists when Things SQL flagged tags or list already resolved."""
    item_type = item.get("type")
    uuid = item.get("uuid")
    if item_type not in ("to-do", "project", "area") or not uuid:
        return item
    tags = item.get("tags")
    if isinstance(tags, list):
        return item
    if tags:
        if item_type == "area":
            resolved = things.tags(area=uuid, **_db())
        else:
            resolved = things.tags(task=uuid, **_db())
        return {**item, "tags": resolved or []}
    return {**item, "tags": []}


LIST_HANDLERS = {
    "inbox": lambda: things.inbox(**_db()),
    "today": lambda: things.today(**_db()),
    "anytime": lambda: things.anytime(**_db()),
    "someday": lambda: things.someday(**_db()),
    "upcoming": lambda: things.upcoming(**_db()),
    "logbook": lambda: things.logbook(**_db()),
    "trash": lambda: things.trash(**_db()),
}


def get_todos(
    list_name: str | None = None,
    project_id: str | None = None,
    area_id: str | None = None,
    tag: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int | None = None,
) -> list[dict]:
    db = _db()

    if search:
        items = things.search(search, **db)
    elif list_name:
        handler = LIST_HANDLERS.get(list_name.lower())
        if handler is None:
            raise ValueError(
                f"Unknown list: {list_name}. "
                f"Use one of: {', '.join(sorted(LIST_HANDLERS))}"
            )
        items = handler()
    else:
        kwargs: dict[str, Any] = {}
        if project_id:
            kwargs["project"] = project_id
        if area_id:
            kwargs["area"] = area_id
        if tag:
            kwargs["tag"] = tag
        if status:
            kwargs["status"] = status
        items = things.tasks(**kwargs, **db)

    return [_serialize(item) for item in _limit(list(items), limit)]


def get_todo(todo_id: str) -> dict:
    item = things.get(todo_id, **_db())
    if item is None:
        raise ValueError(f"To-do not found: {todo_id}")
    serialized = _serialize(item)
    # things.get may leave tags as bool; always resolve for single-item reads.
    if not isinstance(serialized.get("tags"), list):
        tag_titles = things.tags(task=todo_id, **_db())
        serialized["tags"] = tag_titles or []
    return serialized


def get_projects(
    status: str | None = None,
    area_id: str | None = None,
    search: str | None = None,
    limit: int | None = None,
) -> list[dict]:
    db = _db()
    kwargs: dict[str, Any] = {}
    if status:
        kwargs["status"] = status
    if area_id:
        kwargs["area"] = area_id

    if search:
        projects = things.search(search, type="project", **db)
    else:
        projects = things.projects(**kwargs, **db)

    result = []
    for project in _limit(list(projects), limit):
        serialized = _serialize(project)
        todos = things.tasks(project=serialized["uuid"], type="to-do", **db)
        todo_list = list(todos)
        open_count = sum(1 for t in todo_list if t.get("status") == "open")
        total_count = len(todo_list)
        serialized["open_todo_count"] = open_count
        serialized["total_todo_count"] = total_count
        result.append(serialized)
    return result


def get_project(project_id: str) -> dict:
    project = things.get(project_id, **_db())
    if project is None or project.get("type") != "project":
        raise ValueError(f"Project not found: {project_id}")

    serialized = _serialize(project)
    items = things.tasks(project=project_id, include_items=True, **_db())
    serialized["items"] = [_serialize(item) for item in items]
    return serialized


def get_areas() -> list[dict]:
    return [_serialize(area) for area in things.areas(**_db())]


def get_tags() -> list[dict]:
    return [_serialize(tag) for tag in things.tags(**_db())]


def format_json(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, default=str)
