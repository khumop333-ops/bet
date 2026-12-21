# EdgeFootball AI — common tasks
.PHONY: help install test lint dev build system-test download train predict backtest clean

PY := .venv/bin/python
PIP := .venv/bin/pip

help:
	@echo "EdgeFootball AI — make targets:"
	@echo "  install      create venv + install backend deps"
	@echo "  test         run the pytest suite"
	@echo "  dev          start the frontend dev server (port 5173)"
	@echo "  build        type-check + production frontend build"
	@echo "  system-test  send the ntfy connection test (needs NTFY_TOPIC)"
	@echo "  download     download + clean historical data"
	@echo "  train        train Dixon-Coles on the processed dataset"
	@echo "  predict      print today's predictions as JSON"
	@echo "  backtest     out-of-sample evaluation"
	@echo "  clean        remove caches and build output"

install:
	python3 -m venv .venv
	$(PIP) install -r backend/requirements.txt

test:
	$(PY) -m pytest tests/ -q

dev:
	cd frontend && npm run dev

build:
	cd frontend && npm run build

system-test:
	$(PY) -m backend.main system-test

download:
	$(PY) -m backend.main download --seasons 10

train:
	$(PY) -m backend.main train --model dixon_coles

predict:
	$(PY) -m backend.main predict

backtest:
	$(PY) -m backend.main backtest

clean:
	find . -path ./.venv -prune -o -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	rm -rf frontend/dist data/raw data/processed .pytest_cache
