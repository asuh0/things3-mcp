# Things 3 MCP Server

MCP-сервер для [Things 3](https://culturedcode.com/things/) на macOS: чтение через SQLite в Docker, запись через [Things URL Scheme](https://culturedcode.com/things/support/articles/2803573/) и лёгкий **url-bridge** на хосте.

## Архитектура

```
Cursor ──stdio/docker──► things3-mcp (Docker)
                              ├── read  → Things main.sqlite (volume mount, read-only)
                              └── write → url-bridge (macOS host) → open things:///...
```

## Требования

- macOS с установленным Things 3
- Docker Desktop
- Python 3.12+ и [uv](https://docs.astral.sh/uv/) (для bridge и локальной разработки)
- В Things: **Settings → General → Enable Things URLs**

## Быстрый старт

### 1. Конфигурация

```bash
cp .env.example .env
# Отредактируйте THINGS_AUTH_TOKEN и THINGS_DB_HOST_PATH
```

Токен: **Things → Settings → General → Things URLs → Manage**.

Загружается автоматически: `.env` в корне проекта → переменная окружения → SQLite Things (`things.token()`). Для bulk-скриптов и shell достаточно `.env` в корне репозитория — вручную экспортировать `THINGS_AUTH_TOKEN` не нужно.

### 2. Запуск url-bridge (на macOS-хосте)

```bash
make install
make bridge
```

Bridge слушает `http://127.0.0.1:9876` (только localhost).

### 3. Сборка Docker-образа

```bash
make build
```

### 4. Подключение в Cursor

Файл [`.cursor/mcp.json`](.cursor/mcp.json) уже настроен. Перезапустите Cursor или включите сервер **things3** в Settings → MCP.

## MCP Tools

### Чтение (SQLite)

| Tool | Описание |
|------|----------|
| `get_todos` | Inbox, today, anytime, someday, upcoming, logbook, trash + фильтры |
| `get_todo` | Одна задача по UUID |
| `get_projects` | Проекты с counts |
| `get_project` | Проект с items |
| `get_areas` | Области |
| `get_tags` | Теги |

### Создание

| Tool | Команда URL |
|------|-------------|
| `add_todo` | `add` |
| `add_project` | `add-project` |
| `add_json` | `json` |

### Обновление (нужен `THINGS_AUTH_TOKEN`)

| Tool | Команда URL |
|------|-------------|
| `update_todo` | `update` |
| `update_project` | `update-project` |

### Навигация

| Tool | Команда URL |
|------|-------------|
| `show` | `show` |
| `search` | `search` |
| `get_version` | `version` |
| `bridge_health` | Проверка url-bridge |

Параметры tools — camelCase (`checklistItems`, `listId`, …), маппятся на kebab-case URL scheme.

## Переменные окружения

| Переменная | Описание |
|------------|----------|
| `THINGS_AUTH_TOKEN` | Токен URL scheme (для update) |
| `THINGS_DB_HOST_PATH` | Путь к `main.sqlite` на хосте |
| `THINGS_DB_PATH` | Путь внутри контейнера |
| `THINGS_URL_BRIDGE` | URL bridge (`http://host.docker.internal:9876` из Docker) |
| `URL_BRIDGE_PORT` | Порт bridge на хосте (9876) |

## Жизненный цикл: старт и стоп

В системе **два независимых процесса**. Управляются по-разному.

### url-bridge (macOS-хост, порт 9876)

| Действие | Команда |
|----------|---------|
| **Старт** | `make bridge` (блокирует терминал) |
| **Стоп** | `Ctrl+C` в том терминале, или `make stop-bridge` |
| **Проверка** | `curl http://127.0.0.1:9876/health` |

Bridge нужен **только для записи** (`add_*`, `update_*`, `show`, `search`, `get_version`). Чтение работает без него.

### MCP-сервер (Docker)

Cursor **сам** запускает контейнер при подключении к MCP:

```
docker compose run --rm -T things3-mcp
```

| Действие | Кто / как |
|----------|-----------|
| **Старт** | Включить сервер **things3** в Cursor → Settings → MCP (или перезапуск Cursor) |
| **Стоп** | Выключить сервер в Cursor MCP settings; контейнер завершится сам (`--rm`) |
| **Принудительный стоп** | `make stop-mcp` — убивает все контейнеры `things3-mcp-*` |
| **Полная очистка** | `make cleanup` — bridge + все Docker-контейнеры |

**Важно:** это не `docker compose up`. Сервис не висит в фоне постоянно — каждый `docker compose run` создаёт **новый одноразовый контейнер**.

### Почему в Docker видно 2+ контейнера?

Имена вида `things3-mcp-things3-mcp-run-<hash>` — это **отдельные сессии** `docker compose run`, а не реплики одного сервиса.

Типичные причины нескольких контейнеров:

1. **Cursor подключился к MCP** → создал контейнер, ждёт stdio
2. **Ручные тесты** (`docker compose run ...`) без `--entrypoint` → контейнер завис, ждёт MCP-ввод
3. **Повторное подключение Cursor** без остановки предыдущей сессии

Это не баг архитектуры — «зависшие» контейнеры нужно убирать:

```bash
make stop-mcp
# или
docker ps --filter "name=things3-mcp" -q | xargs docker stop
```

### Локальный запуск без Docker (разработка)

```bash
make mcp-run    # stdio MCP на хосте, без контейнера
```

## Документация для ИИ-агентов

См. [docs/AI-GUIDE.md](docs/AI-GUIDE.md) — оптимизированный справочник по tools, workflows и error handling для LLM.

## Разработка

```bash
make install      # uv sync
make test         # unit tests
make lint         # ruff
make mcp-run      # локально без Docker (stdio)
```

Интеграционные тесты (реальная БД):

```bash
uv run --extra dev pytest tests/ -v -m integration
```

## Troubleshooting

| Проблема | Решение |
|----------|---------|
| `URL bridge is not reachable` | Запустите `make bridge` на macOS |
| `Things database not found` | Проверьте `THINGS_DB_HOST_PATH` в `.env` |
| `THINGS_AUTH_TOKEN is required` | Добавьте токен в `.env` |
| Задача не появляется сразу | SQLite sync может отставать на несколько секунд |

## Безопасность

- `.env` не коммитится
- Bridge слушает только `127.0.0.1`
- БД монтируется read-only (`:ro`)
- Перегенерируйте токен после тестов, если он был опубликован

## Лицензия

MIT
