.PHONY: help install run migrate seed test lint format clean docker-up docker-down

help:
	@echo "Inclusion Analytics Platform — Backend Commands"
	@echo "================================================"
	@echo "make run        - Run local development server (uvicorn)"
	@echo "make migrate    - Apply Alembic database migrations"
	@echo "make seed       - Seed demo tenants, users, and 1,500 employees"
	@echo "make test       - Execute pytest test suite with coverage"
	@echo "make lint       - Run ruff, flake8, and black check"
	@echo "make format     - Automatically format code with black and ruff"
	@echo "make docker-up  - Start services via docker-compose"
	@echo "make docker-down- Stop docker-compose services"

install:
	pip install -r requirements.txt

run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

migrate:
	alembic upgrade head

seed:
	python scripts/seed.py

test:
	pytest tests/ -v --cov=app --cov-report=term-missing

lint:
	flake8 app/ tests/
	black --check app/ tests/
	ruff check app/ tests/

format:
	black app/ tests/
	ruff check --fix app/ tests/

docker-up:
	docker-compose up --build -d

docker-down:
	docker-compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .coverage htmlcov

