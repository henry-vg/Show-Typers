.PHONY: install run test lint format

install:
	uv sync

run:
	@uv run python -m show_typers

run-no-uv:
	@python3 -m show_typers

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .
