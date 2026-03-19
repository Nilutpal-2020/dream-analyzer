SHELL := /bin/bash

VENV := venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/pytest
UVICORN := $(VENV)/bin/uvicorn
APP := app.main:app
HOST := 127.0.0.1
PORT := 8000
LOG_DIR := logs
RUN_DIR := run
PID_FILE := $(RUN_DIR)/dream-analyzer.pid
LOG_FILE := $(LOG_DIR)/dream-analyzer.log

.PHONY: help venv install install-dev run test start stop restart status logs docker-build docker-up docker-down docker-logs clean

help:
	@echo "Available targets:"
	@echo "  make venv        Create the virtualenv if missing"
	@echo "  make install     Install runtime and dev dependencies"
	@echo "  make install-dev Alias for install"
	@echo "  make run         Run the API in the foreground with reload"
	@echo "  make test        Run the test suite"
	@echo "  make start       Start the API in background using nohup"
	@echo "  make stop        Stop the background API process"
	@echo "  make restart     Restart the background API process"
	@echo "  make status      Show whether the background API is running"
	@echo "  make logs        Tail the API log file"
	@echo "  make docker-build Build the Docker image"
	@echo "  make docker-up    Start API and Redis with docker compose"
	@echo "  make docker-down  Stop docker compose services"
	@echo "  make docker-logs  Tail docker compose logs"
	@echo "  make clean       Remove runtime artifacts"

venv:
	@test -d "$(VENV)" || python3 -m venv "$(VENV)"

install: venv
	"$(PIP)" install -r requirements-dev.txt
	"$(PIP)" install -e .

install-dev: install

run:
	@test -x "$(UVICORN)" || (echo "Missing $(UVICORN). Run 'make install' first." && exit 1)
	"$(UVICORN)" $(APP) --reload --host "$(HOST)" --port "$(PORT)"

test:
	@test -x "$(PYTEST)" || (echo "Missing $(PYTEST). Run 'make install' first." && exit 1)
	"$(PYTEST)"

start:
	@test -x "$(UVICORN)" || (echo "Missing $(UVICORN). Run 'make install' first." && exit 1)
	@mkdir -p "$(LOG_DIR)" "$(RUN_DIR)"
	@if [ -f "$(PID_FILE)" ] && kill -0 "$$(cat "$(PID_FILE)")" 2>/dev/null; then \
		echo "API already running with PID $$(cat "$(PID_FILE)")"; \
		exit 0; \
	fi
	@nohup "$(UVICORN)" $(APP) --host "$(HOST)" --port "$(PORT)" </dev/null >>"$(LOG_FILE)" 2>&1 & echo $$! >"$(PID_FILE)"
	@sleep 1
	@if kill -0 "$$(cat "$(PID_FILE)")" 2>/dev/null; then \
		echo "API started with PID $$(cat "$(PID_FILE)")"; \
		echo "Logs: $(LOG_FILE)"; \
	else \
		echo "API failed to start. Check $(LOG_FILE)"; \
		rm -f "$(PID_FILE)"; \
		exit 1; \
	fi

stop:
	@if [ ! -f "$(PID_FILE)" ]; then \
		echo "No PID file found. API is not running."; \
		exit 0; \
	fi
	@if kill -0 "$$(cat "$(PID_FILE)")" 2>/dev/null; then \
		kill "$$(cat "$(PID_FILE)")"; \
		sleep 1; \
		if kill -0 "$$(cat "$(PID_FILE)")" 2>/dev/null; then \
			echo "API did not stop gracefully; sending SIGKILL"; \
			kill -9 "$$(cat "$(PID_FILE)")"; \
		fi; \
		echo "API stopped"; \
	else \
		echo "Stale PID file found"; \
	fi
	@rm -f "$(PID_FILE)"

restart: stop start

status:
	@if [ -f "$(PID_FILE)" ] && kill -0 "$$(cat "$(PID_FILE)")" 2>/dev/null; then \
		echo "API running with PID $$(cat "$(PID_FILE)") on $(HOST):$(PORT)"; \
	else \
		rm -f "$(PID_FILE)"; \
		echo "API is not running"; \
	fi

logs:
	@mkdir -p "$(LOG_DIR)"
	@touch "$(LOG_FILE)"
	@tail -f "$(LOG_FILE)"

docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f

clean:
	@rm -rf "$(RUN_DIR)" "$(LOG_DIR)" build *.egg-info .pytest_cache
