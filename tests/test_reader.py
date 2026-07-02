import pytest

from things3_mcp import reader


@pytest.fixture
def db_path(monkeypatch):
    path = (
        "/Users/asuho/Library/Group Containers/JLMPQHK86H.com.culturedcode.ThingsMac/"
        "ThingsData-SU3AS/Things Database.thingsdatabase/main.sqlite"
    )
    monkeypatch.setenv("THINGS_DB_PATH", path)
    reader._db_kwargs = None
    return path


@pytest.mark.integration
def test_get_todos_today(db_path):
    todos = reader.get_todos(list_name="today", limit=5)
    assert isinstance(todos, list)


@pytest.mark.integration
def test_get_areas(db_path):
    areas = reader.get_areas()
    assert isinstance(areas, list)


@pytest.mark.integration
def test_get_tags(db_path):
    tags = reader.get_tags()
    assert isinstance(tags, list)


@pytest.mark.integration
def test_get_projects(db_path):
    projects = reader.get_projects(limit=5)
    assert isinstance(projects, list)
    if projects:
        assert "open_todo_count" in projects[0]
