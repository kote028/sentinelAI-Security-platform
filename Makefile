PYTHON ?= python3
PY = .venv/bin/python
COMPOSE = docker compose
.PHONY: setup dev build test lint format migrate seed train evaluate security-scan demo research logs down
setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r backend/requirements.lock
	cd frontend && npm ci
	$(PY) scripts/setup_env.py
	$(MAKE) migrate
dev: migrate
	@bash scripts/dev.sh
build:
	cd frontend && npm run build
test:
	$(PY) -m pytest --cov=backend.app --cov-fail-under=80 backend/tests security firmware_lab ml/tests rag
	cd frontend && npm test
lint:
	.venv/bin/ruff check backend/app backend/tests
	cd frontend && npm run lint
format:
	.venv/bin/ruff format backend
migrate:
	.venv/bin/alembic upgrade head
seed: migrate
	$(PY) -c 'from security.lab import samples; print("Available built-in samples:", ", ".join(x["id"] for x in samples()))'
train:
	$(PY) -m pip install -r ml/requirements-training.txt
	$(PY) -m ml.training.train
evaluate:
	$(PY) -m json.tool ml/evaluation/results.json
security-scan:
	$(PY) -m pytest -q backend/tests security firmware_lab ml/tests rag
	cd frontend && npm audit --omit=dev
demo:
	$(PYTHON) scripts/setup_env.py
	$(COMPOSE) -f docker-compose.yml -f docker-compose.dev.yml up --build -d --wait
research:
	$(PY) -m security.fuzzing.record
	$(PY) -m unittest security.test_lab firmware_lab.secure_boot.test_lab
logs:
	$(COMPOSE) logs -f
down:
	$(COMPOSE) down

.PHONY: research-container
research-container:
	$(COMPOSE) -f docker-compose.research.yml run --build --rm laboratory
