VENV := .venv
BIN := $(VENV)/bin
PY := $(BIN)/python

.PHONY: install check test lint format db-init api openapi ui demo

install:
	python3 -m venv $(VENV)
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -e ".[dev,db,extraction,llm,api,vector,ml,eval]"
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
	$(BIN)/uvicorn --factory etics.interfaces.api.app:create_app --port 8001

openapi:
	$(PY) -m etics.interfaces.api.openapi

ui:
	$(BIN)/uvicorn --factory etics.interfaces.api.ui_app:create_ui_app --port 8080

# M17 : pipeline complet sur un corpus synthétique, base dédiée, puis lance le front (M18).
demo:
	$(PY) -m scripts.demo
