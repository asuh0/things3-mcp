.PHONY: install bridge build test mcp-run lint stop-bridge stop-mcp cleanup

install:
	uv sync --all-extras

bridge:
	uv run --extra bridge python scripts/url_bridge.py

build:
	docker compose build

test:
	uv run --extra dev pytest tests/ -v

mcp-run:
	uv run things3-mcp

lint:
	uv run --extra dev ruff check src/ tests/ scripts/

# Stop url-bridge process on port 9876
stop-bridge:
	@pid=$$(lsof -ti :9876 2>/dev/null); \
	if [ -n "$$pid" ]; then kill $$pid && echo "url-bridge stopped"; else echo "url-bridge not running"; fi

# Stop all orphaned things3-mcp Docker run containers
stop-mcp:
	@ids=$$(docker ps -q --filter "name=things3-mcp" 2>/dev/null); \
	if [ -n "$$ids" ]; then docker stop $$ids; fi; \
	ids=$$(docker ps -aq --filter "name=things3-mcp" 2>/dev/null); \
	if [ -n "$$ids" ]; then docker rm $$ids; fi; \
	echo "things3-mcp containers stopped"

# Stop both bridge and Docker containers
cleanup: stop-bridge stop-mcp
