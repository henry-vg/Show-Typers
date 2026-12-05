.PHONY: install run run-no-uv test lint format

install:
	@uv sync

run:
	@uv run python -m show_typers

run-words-dir:
	@uv run python -m show_typers --words-dir $(filter-out $@,$(MAKECMDGOALS))

help:
	@uv run python -m show_typers --help

test:
	@uv run pytest

lint:
	@uv run ruff check .
	@uv run ruff format --check .

format:
	@uv run ruff check --fix .
	@uv run ruff format .
