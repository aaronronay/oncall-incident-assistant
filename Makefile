PY ?= python3
VENV = .venv
BIN = $(VENV)/bin
URL ?= http://localhost:8000

.PHONY: setup run test load chaos-latency chaos-errors chaos-db chaos-clear

setup:
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -q -r requirements-dev.txt

run:
	CHAOS_ENABLED=true $(BIN)/uvicorn app.main:app --reload --port 8000

test:
	$(BIN)/pytest -q

load:
	$(BIN)/python chaos/load.py --url $(URL)

chaos-latency:
	$(BIN)/python chaos/break.py --url $(URL) latency --ms 1500

chaos-errors:
	$(BIN)/python chaos/break.py --url $(URL) errors --rate 0.3

chaos-db:
	$(BIN)/python chaos/break.py --url $(URL) db

chaos-clear:
	$(BIN)/python chaos/break.py --url $(URL) clear
