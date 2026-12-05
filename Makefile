VENV := .venv
BIN := $(VENV)/bin
PY := $(BIN)/python

.PHONY: install check test lint format db-init api openapi ui

install:
	python3 -m venv $(VENV)
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -e ".[dev,db,extraction,llm,api,vector,ml]"
	$(BIN)/pre-commit install || true

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .
	$(BIN)/mypy
	$(BIN)/lint-imports

test:
	$(BIN)/pytest -m "not integration"

check: lint test

format:
	$(BIN)/ruff check --fix .
	$(BIN)/ruff format .

# Cibles livrées par les modules suivants (db-init : M3).
db-init:
	$(PY) -m etics.infrastructure.persistence.database

api:
	@echo "TODO(M10): lancer l'API FastAPI" >&2; exit 1

openapi:
	@echo "TODO(M10): exporter docs/openapi.json" >&2; exit 1

ui:
	$(BIN)/uvicorn --factory etics.interfaces.api.visual_app:create_visual_app --port 8080
