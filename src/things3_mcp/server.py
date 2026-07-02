import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from things3_mcp import bridge as url_bridge_client
from things3_mcp import reader
from things3_mcp.params import extract_tool_params, merge_tool_params
from things3_mcp.url_scheme import build_url, redact_url

mcp = FastMCP("things3")


def _execute(command: str, uuid: str | None = None, **params: Any) -> str:
    url = build_url(command, uuid=uuid, **params)
    result = url_bridge_client.execute_url(url)
    if isinstance(result, dict) and "url" in result:
        result = {**result, "url": redact_url(result["url"])}
    return json.dumps(result, indent=2, ensure_ascii=False)


@mcp.tool()
def get_todos(
    list: str | None = None,
    projectId: str | None = None,
    areaId: str | None = None,
    tag: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int | None = 50,
) -> str:
    """Get to-dos with flexible filtering by list, project, area, tag, status, or search."""
    data = reader.get_todos(
        list_name=list,
        project_id=projectId,
        area_id=areaId,
        tag=tag,
        status=status,
        search=search,
        limit=limit,
    )
    return reader.format_json(data)


@mcp.tool()
def get_todo(id: str) -> str:
    """Get a single to-do by UUID with full details including tags."""
    return reader.format_json(reader.get_todo(id))


@mcp.tool()
def get_projects(
    status: str | None = None,
    areaId: str | None = None,
    search: str | None = None,
    limit: int | None = 50,
) -> str:
    """List projects with open/total to-do counts."""
    data = reader.get_projects(status=status, area_id=areaId, search=search, limit=limit)
    return reader.format_json(data)


@mcp.tool()
def get_project(id: str) -> str:
    """Get a single project by UUID with headings and organized to-dos."""
    return reader.format_json(reader.get_project(id))


@mcp.tool()
def get_areas() -> str:
    """List all areas."""
    return reader.format_json(reader.get_areas())


@mcp.tool()
def get_tags() -> str:
    """List all tags."""
    return reader.format_json(reader.get_tags())


@mcp.tool()
def add_todo(**params: Any) -> str:
    """Create a to-do using the Things URL scheme (add command)."""
    return _execute("add", **extract_tool_params(**params))


@mcp.tool()
def add_project(**params: Any) -> str:
    """Create a project using the Things URL scheme (add-project command)."""
    return _execute("add-project", **extract_tool_params(**params))


@mcp.tool()
def add_json(items: list[dict], reveal: bool | None = None) -> str:
    """Bulk create or update using the Things JSON format."""
    params: dict[str, Any] = {"data": items}
    if reveal is not None:
        params["reveal"] = reveal
    return _execute("json", **params)


@mcp.tool()
def update_todo(
    id: str,
    title: str | None = None,
    notes: str | None = None,
    prependNotes: str | None = None,
    appendNotes: str | None = None,
    when: str | None = None,
    deadline: str | None = None,
    tags: str | None = None,
    addTags: str | None = None,
    checklistItems: str | None = None,
    prependChecklistItems: str | None = None,
    appendChecklistItems: str | None = None,
    list: str | None = None,
    listId: str | None = None,
    heading: str | None = None,
    headingId: str | None = None,
    completed: bool | None = None,
    canceled: bool | None = None,
    reveal: bool | None = None,
    duplicate: bool | None = None,
    creationDate: str | None = None,
    completionDate: str | None = None,
    params: dict[str, Any] | None = None,
) -> str:
    """Update an existing to-do by ID. Requires THINGS_AUTH_TOKEN.

    Pass fields flat (tags, title, completed, …) or nested in `params`.
    Use tags=\"\" to clear all tags.
    """
    fields = merge_tool_params(
        params=params,
        title=title,
        notes=notes,
        prependNotes=prependNotes,
        appendNotes=appendNotes,
        when=when,
        deadline=deadline,
        tags=tags,
        addTags=addTags,
        checklistItems=checklistItems,
        prependChecklistItems=prependChecklistItems,
        appendChecklistItems=appendChecklistItems,
        list=list,
        listId=listId,
        heading=heading,
        headingId=headingId,
        completed=completed,
        canceled=canceled,
        reveal=reveal,
        duplicate=duplicate,
        creationDate=creationDate,
        completionDate=completionDate,
    )
    return _execute("update", uuid=id, **fields)


@mcp.tool()
def update_project(
    id: str,
    title: str | None = None,
    notes: str | None = None,
    prependNotes: str | None = None,
    appendNotes: str | None = None,
    when: str | None = None,
    deadline: str | None = None,
    tags: str | None = None,
    addTags: str | None = None,
    area: str | None = None,
    areaId: str | None = None,
    completed: bool | None = None,
    canceled: bool | None = None,
    reveal: bool | None = None,
    duplicate: bool | None = None,
    creationDate: str | None = None,
    completionDate: str | None = None,
    params: dict[str, Any] | None = None,
) -> str:
    """Update an existing project by ID. Requires THINGS_AUTH_TOKEN."""
    fields = merge_tool_params(
        params=params,
        title=title,
        notes=notes,
        prependNotes=prependNotes,
        appendNotes=appendNotes,
        when=when,
        deadline=deadline,
        tags=tags,
        addTags=addTags,
        area=area,
        areaId=areaId,
        completed=completed,
        canceled=canceled,
        reveal=reveal,
        duplicate=duplicate,
        creationDate=creationDate,
        completionDate=completionDate,
    )
    return _execute("update-project", uuid=id, **fields)


@mcp.tool()
def show(id: str | None = None, query: str | None = None, filter: str | None = None) -> str:
    """Navigate Things to an item, project, area, or built-in list."""
    params: dict[str, Any] = {}
    if id is not None:
        params["id"] = id
    if query is not None:
        params["query"] = query
    if filter is not None:
        params["filter"] = filter
    return _execute("show", **params)


@mcp.tool()
def search(query: str | None = None) -> str:
    """Open the Things search screen with an optional query."""
    params: dict[str, Any] = {}
    if query is not None:
        params["query"] = query
    return _execute("search", **params)


@mcp.tool()
def get_version() -> str:
    """Get Things URL scheme and client version info."""
    return _execute("version")


@mcp.tool()
def bridge_health() -> str:
    """Check whether the macOS URL bridge is running and reachable."""
    return reader.format_json(url_bridge_client.check_bridge_health())


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
